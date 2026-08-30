from decimal import Decimal
from django.utils import timezone
from .models import AccountSettings, Trade


def calculate_dashboard_stats(trades_queryset=None, user=None):
    """
    Computes summary trading statistics, win rate, profit factor, risk stats,
    streaks, and current account equity scoped to a user.
    """
    settings = AccountSettings.get_settings(user)
    initial_balance = settings.initial_balance

    if trades_queryset is None:
        if user and user.is_authenticated:
            trades_queryset = Trade.objects.filter(user=user)
        else:
            trades_queryset = Trade.objects.none()

    # Get all trades list for python processing
    all_trades = list(trades_queryset.order_by('entry_date', 'id'))
    closed_trades = [t for t in all_trades if t.is_closed]
    open_trades = [t for t in all_trades if t.is_open]
    cancelled_trades = [t for t in all_trades if t.is_cancelled]

    winning_trades = [t for t in closed_trades if t.pnl > Decimal('0.00')]
    losing_trades = [t for t in closed_trades if t.pnl < Decimal('0.00')]
    breakeven_trades = [t for t in closed_trades if t.pnl == Decimal('0.00')]

    total_trades_count = len(all_trades)
    closed_count = len(closed_trades)
    wins_count = len(winning_trades)
    losses_count = len(losing_trades)
    be_count = len(breakeven_trades)
    open_count = len(open_trades)
    cancelled_count = len(cancelled_trades)

    # Financial sums
    total_pnl = sum((t.pnl for t in closed_trades), Decimal('0.00'))
    gross_profit = sum((t.pnl for t in winning_trades), Decimal('0.00'))
    gross_loss = sum((abs(t.pnl) for t in losing_trades), Decimal('0.00'))
    current_balance = initial_balance + total_pnl

    total_pnl_percent = Decimal('0.00')
    if initial_balance > Decimal('0.00'):
        total_pnl_percent = (total_pnl / initial_balance) * Decimal('100.0')

    # Win rate
    win_rate = Decimal('0.00')
    loss_rate = Decimal('0.00')
    if closed_count > 0:
        win_rate = (Decimal(wins_count) / Decimal(closed_count)) * Decimal('100.0')
        loss_rate = (Decimal(losses_count) / Decimal(closed_count)) * Decimal('100.0')

    # Profit Factor
    if gross_loss > Decimal('0.00'):
        profit_factor = gross_profit / gross_loss
    elif gross_profit > Decimal('0.00'):
        profit_factor = Decimal('99.99')  # Infinite / all winning
    else:
        profit_factor = Decimal('0.00')

    # Averages
    avg_win = (gross_profit / Decimal(wins_count)) if wins_count > 0 else Decimal('0.00')
    avg_loss = (gross_loss / Decimal(losses_count)) if losses_count > 0 else Decimal('0.00')

    # Realized R-Multiple average
    realized_r_list = [t.realized_rr for t in closed_trades if t.risk_amount > Decimal('0.00')]
    avg_realized_rr = (sum(realized_r_list) / Decimal(len(realized_r_list))) if realized_r_list else Decimal('0.00')

    # Planned R:R average
    planned_r_list = [t.planned_rr for t in all_trades if t.planned_rr > Decimal('0.00')]
    avg_planned_rr = (sum(planned_r_list) / Decimal(len(planned_r_list))) if planned_r_list else Decimal('0.00')

    # Best & Worst Trades
    best_trade = max(closed_trades, key=lambda t: t.pnl) if closed_trades else None
    worst_trade = min(closed_trades, key=lambda t: t.pnl) if closed_trades else None

    # Streaks calculation
    max_win_streak = 0
    max_loss_streak = 0
    cur_streak_count = 0
    cur_streak_type = None  # 'WIN' or 'LOSS'

    temp_win_streak = 0
    temp_loss_streak = 0

    for t in closed_trades:
        if t.pnl > Decimal('0.00'):
            temp_win_streak += 1
            temp_loss_streak = 0
            if temp_win_streak > max_win_streak:
                max_win_streak = temp_win_streak
            if cur_streak_type == 'WIN':
                cur_streak_count += 1
            else:
                cur_streak_type = 'WIN'
                cur_streak_count = 1
        elif t.pnl < Decimal('0.00'):
            temp_loss_streak += 1
            temp_win_streak = 0
            if temp_loss_streak > max_loss_streak:
                max_loss_streak = temp_loss_streak
            if cur_streak_type == 'LOSS':
                cur_streak_count += 1
            else:
                cur_streak_type = 'LOSS'
                cur_streak_count = 1
        else:
            temp_win_streak = 0
            temp_loss_streak = 0

    return {
        'settings': settings,
        'currency_symbol': settings.currency_symbol,
        'initial_balance': initial_balance,
        'current_balance': current_balance,
        'total_pnl': total_pnl,
        'total_pnl_percent': total_pnl_percent,
        'is_net_positive': total_pnl >= Decimal('0.00'),
        'total_trades': total_trades_count,
        'closed_count': closed_count,
        'open_count': open_count,
        'cancelled_count': cancelled_count,
        'wins_count': wins_count,
        'losses_count': losses_count,
        'be_count': be_count,
        'win_rate': round(float(win_rate), 1),
        'loss_rate': round(float(loss_rate), 1),
        'profit_factor': round(float(profit_factor), 2),
        'gross_profit': gross_profit,
        'gross_loss': gross_loss,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'avg_realized_rr': round(float(avg_realized_rr), 2),
        'avg_planned_rr': round(float(avg_planned_rr), 2),
        'best_trade': best_trade,
        'worst_trade': worst_trade,
        'max_win_streak': max_win_streak,
        'max_loss_streak': max_loss_streak,
        'current_streak_type': cur_streak_type,
        'current_streak_count': cur_streak_count,
    }


def get_equity_curve_data(user=None):
    """
    Builds time-series equity curve progression points for Chart.js scoped to a user.
    """
    settings = AccountSettings.get_settings(user)
    initial_balance = settings.initial_balance

    if user and user.is_authenticated:
        closed_trades = list(Trade.objects.filter(user=user, status='CLOSED', exit_price__isnull=False).order_by('entry_date', 'id'))
    else:
        closed_trades = []

    labels = ['Start']
    balances = [float(initial_balance)]
    pnl_history = [0.0]
    trade_meta = [{
        'ticker': 'START',
        'date': 'Initial Capital',
        'pnl': 0.0,
        'balance': float(initial_balance),
        'is_win': None,
        'setup': '',
        'r_mult': 0.0,
    }]

    running_balance = initial_balance

    for i, t in enumerate(closed_trades, 1):
        running_balance += t.pnl
        trade_date_str = t.entry_date.strftime('%b %d')
        labels.append(f"#{i} {t.ticker}")
        balances.append(round(float(running_balance), 2))
        pnl_history.append(round(float(t.pnl), 2))
        trade_meta.append({
            'ticker': t.ticker,
            'date': t.entry_date.strftime('%b %d, %Y'),
            'pnl': round(float(t.pnl), 2),
            'pnl_percent': round(float(t.pnl_percent), 2),
            'balance': round(float(running_balance), 2),
            'is_win': t.is_winner,
            'setup': t.setup or 'Discretionary',
            'r_mult': round(float(t.realized_rr), 2),
            'rating': t.execution_rating or 0,
        })

    return {
        'labels': labels,
        'balances': balances,
        'pnl_history': pnl_history,
        'trade_meta': trade_meta,
        'currency_symbol': settings.currency_symbol,
        'initial_balance': float(initial_balance),
        'current_balance': float(running_balance),
    }
