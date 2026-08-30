import json
from decimal import Decimal
from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from django.contrib.auth import update_session_auth_hash
from django.db.models import Q
from django.core.serializers.json import DjangoJSONEncoder

from .models import Trade, AccountSettings
from .forms import TradeForm, AccountSettingsForm, UserProfileForm, CustomPasswordChangeForm
from .services import calculate_dashboard_stats, get_equity_curve_data


@login_required
def index(request):
    """
    Main single-page application dashboard.
    Renders stats, chart dataset, and the trades list scoped to request.user.
    """
    settings = AccountSettings.get_settings(request.user)
    stats = calculate_dashboard_stats(user=request.user)
    chart_data = get_equity_curve_data(user=request.user)
    trades = Trade.objects.filter(user=request.user).order_by('-entry_date', '-id')

    # Distinct setups for filter suggestion
    setups = list(Trade.objects.filter(user=request.user).exclude(setup='').values_list('setup', flat=True).distinct()[:15])

    context = {
        'settings': settings,
        'stats': stats,
        'trades': trades,
        'setups': setups,
        'emotions': Trade.EMOTION_CHOICES,
        'chart_data_json': json.dumps(chart_data, cls=DjangoJSONEncoder),
    }
    return render(request, 'journal/index.html', context)


@login_required
def trade_list_partial(request):
    """
    HTMX endpoint for dynamic searching, filtering, and sorting of trades scoped to user.
    """
    trades = Trade.objects.filter(user=request.user)

    # Search query
    q = request.GET.get('q', '').strip()
    if q:
        trades = trades.filter(
            Q(ticker__icontains=q) |
            Q(setup__icontains=q) |
            Q(entry_trigger__icontains=q) |
            Q(exit_trigger__icontains=q) |
            Q(notes__icontains=q)
        )

    # Status filter
    status = request.GET.get('status', 'ALL')
    if status in ['OPEN', 'CLOSED', 'CANCELLED']:
        trades = trades.filter(status=status)

    # Setup filter
    setup_filter = request.GET.get('setup', '')
    if setup_filter:
        trades = trades.filter(setup__iexact=setup_filter)

    # Emotion filter
    emotion_filter = request.GET.get('emotion', '')
    if emotion_filter:
        trades = trades.filter(emotion=emotion_filter)

    # Rating filter
    rating_filter = request.GET.get('rating', '')
    if rating_filter and rating_filter.isdigit():
        trades = trades.filter(execution_rating=int(rating_filter))

    # Outcome filter (Win/Loss/BE)
    outcome = request.GET.get('outcome', 'ALL')
    trades_list = list(trades)
    if outcome == 'WIN':
        trades_list = [t for t in trades_list if t.is_winner]
    elif outcome == 'LOSS':
        trades_list = [t for t in trades_list if t.is_loser]
    elif outcome == 'BE':
        trades_list = [t for t in trades_list if t.is_breakeven]

    # Sorting
    sort = request.GET.get('sort', 'date_desc')
    if sort == 'date_asc':
        trades_list.sort(key=lambda t: (t.entry_date, t.id))
    elif sort == 'date_desc':
        trades_list.sort(key=lambda t: (t.entry_date, t.id), reverse=True)
    elif sort == 'pnl_desc':
        trades_list.sort(key=lambda t: t.pnl, reverse=True)
    elif sort == 'pnl_asc':
        trades_list.sort(key=lambda t: t.pnl)
    elif sort == 'risk_desc':
        trades_list.sort(key=lambda t: t.risk_amount, reverse=True)
    elif sort == 'rating_desc':
        trades_list.sort(key=lambda t: t.execution_rating or 0, reverse=True)

    settings = AccountSettings.get_settings(request.user)
    context = {
        'trades': trades_list,
        'settings': settings,
    }
    return render(request, 'journal/partials/trade_table.html', context)


@login_required
def stats_partial(request):
    """
    HTMX endpoint to refresh the collapsible top stats banner and navbar metrics.
    """
    stats = calculate_dashboard_stats(user=request.user)
    context = {
        'stats': stats,
        'settings': stats['settings'],
    }
    return render(request, 'journal/partials/stats_banner.html', context)


@login_required
def chart_data_api(request):
    """
    JSON endpoint for equity curve and P&L history scoped to request.user.
    """
    data = get_equity_curve_data(user=request.user)
    return JsonResponse(data)


@login_required
def trade_create(request):
    """
    HTMX modal endpoint for creating a new trade for request.user.
    """
    settings = AccountSettings.get_settings(request.user)
    if request.method == 'POST':
        form = TradeForm(request.POST, request.FILES)
        if form.is_valid():
            trade = form.save(commit=False)
            trade.user = request.user
            trade.save()
            response = HttpResponse('<div id="modal-container"></div>')
            response['HX-Trigger'] = json.dumps({
                'tradeListChanged': True,
                'statsUpdated': True,
                'showNotification': 'Trade logged successfully!'
            })
            return response
    else:
        form = TradeForm()

    context = {
        'form': form,
        'title': 'Log New Trade',
        'is_edit': False,
        'settings': settings,
    }
    return render(request, 'journal/partials/trade_form_modal.html', context)


@login_required
def trade_edit(request, pk):
    """
    HTMX modal endpoint for editing an existing trade belonging to request.user.
    """
    trade = get_object_or_404(Trade, pk=pk, user=request.user)
    settings = AccountSettings.get_settings(request.user)
    if request.method == 'POST':
        form = TradeForm(request.POST, request.FILES, instance=trade)
        if form.is_valid():
            form.save()
            response = HttpResponse('<div id="modal-container"></div>')
            response['HX-Trigger'] = json.dumps({
                'tradeListChanged': True,
                'statsUpdated': True,
                'showNotification': f'Trade #{trade.ticker} updated!'
            })
            return response
    else:
        form = TradeForm(instance=trade)

    context = {
        'form': form,
        'trade': trade,
        'title': f'Edit Trade — {trade.ticker}',
        'is_edit': True,
        'settings': settings,
    }
    return render(request, 'journal/partials/trade_form_modal.html', context)


@login_required
@require_http_methods(['DELETE', 'POST'])
def trade_delete(request, pk):
    """
    HTMX endpoint for deleting a trade belonging to request.user.
    """
    trade = get_object_or_404(Trade, pk=pk, user=request.user)
    ticker = trade.ticker
    trade.delete()
    response = HttpResponse('<div id="modal-container"></div>')
    response['HX-Trigger'] = json.dumps({
        'tradeListChanged': True,
        'statsUpdated': True,
        'showNotification': f'Trade {ticker} deleted.'
    })
    return response


@login_required
def trade_detail(request, pk):
    """
    HTMX modal endpoint for viewing detailed trade notes, psychology, and screenshot lightbox.
    """
    trade = get_object_or_404(Trade, pk=pk, user=request.user)
    settings = AccountSettings.get_settings(request.user)
    context = {
        'trade': trade,
        'settings': settings,
    }
    return render(request, 'journal/partials/trade_detail_modal.html', context)


@login_required
def account_settings_view(request):
    """
    HTMX modal endpoint for modifying account capital, linking backup email,
    and updating account password.
    """
    settings = AccountSettings.get_settings(request.user)
    active_tab = request.GET.get('tab', 'capital')

    settings_form = AccountSettingsForm(instance=settings)
    profile_form = UserProfileForm(initial={'email': request.user.email})
    password_form = CustomPasswordChangeForm(user=request.user)

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'save_capital':
            settings_form = AccountSettingsForm(request.POST, instance=settings)
            if settings_form.is_valid():
                settings_form.save()
                response = HttpResponse('<div id="modal-container"></div>')
                response['HX-Trigger'] = json.dumps({
                    'tradeListChanged': True,
                    'statsUpdated': True,
                    'showNotification': 'Account capital settings updated!'
                })
                return response
            active_tab = 'capital'

        elif action == 'save_profile':
            profile_form = UserProfileForm(request.POST)
            if profile_form.is_valid():
                request.user.email = profile_form.cleaned_data['email']
                request.user.save()
                response = HttpResponse('<div id="modal-container"></div>')
                response['HX-Trigger'] = json.dumps({
                    'showNotification': 'Backup recovery email updated!'
                })
                return response
            active_tab = 'profile'

        elif action == 'save_password':
            password_form = CustomPasswordChangeForm(user=request.user, data=request.POST)
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)  # Keep user logged in
                response = HttpResponse('<div id="modal-container"></div>')
                response['HX-Trigger'] = json.dumps({
                    'showNotification': 'Password changed successfully!'
                })
                return response
            active_tab = 'security'

    context = {
        'settings': settings,
        'settings_form': settings_form,
        'profile_form': profile_form,
        'password_form': password_form,
        'active_tab': active_tab,
    }
    return render(request, 'journal/partials/settings_modal.html', context)


@login_required
def seed_demo_trades(request):
    """
    Helper endpoint to re-seed sample demo data for current user.
    """
    from django.core.management import call_command
    call_command('seed_demo_data', username=request.user.username)
    return redirect('journal:index')
