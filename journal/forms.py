from decimal import Decimal
from django import forms
from django.utils import timezone
from .models import Trade, AccountSettings


class TradeForm(forms.ModelForm):
    entry_date = forms.DateTimeField(
        required=False,
        widget=forms.DateTimeInput(
            format='%Y-%m-%dT%H:%M',
            attrs={
                'type': 'datetime-local',
                'class': 'w-full px-3.5 py-2.5 bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-xl text-zinc-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-emerald-500 text-base transition shadow-sm',
            }
        )
    )
    exit_date = forms.DateTimeField(
        required=False,
        widget=forms.DateTimeInput(
            format='%Y-%m-%dT%H:%M',
            attrs={
                'type': 'datetime-local',
                'class': 'w-full px-3.5 py-2.5 bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-xl text-zinc-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-emerald-500 text-base transition shadow-sm',
            }
        )
    )

    class Meta:
        model = Trade
        fields = [
            'ticker',
            'status',
            'entry_date',
            'exit_date',
            'quantity',
            'entry_price',
            'target_price',
            'stop_loss',
            'exit_price',
            'commission',
            'setup',
            'entry_trigger',
            'exit_trigger',
            'notes',
            'emotion',
            'execution_rating',
            'screenshot',
        ]
        widgets = {
            'ticker': forms.TextInput(attrs={
                'class': 'w-full px-3.5 py-2.5 bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-xl text-zinc-900 dark:text-white font-mono uppercase font-bold tracking-wider focus:outline-none focus:ring-2 focus:ring-emerald-500 text-base transition shadow-sm',
                'placeholder': 'e.g. NVDA, AAPL, BTCUSDT',
                'autocomplete': 'off',
                'required': 'required',
            }),
            'status': forms.Select(attrs={
                'class': 'w-full px-3.5 py-2.5 bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-xl text-zinc-900 dark:text-white font-medium focus:outline-none focus:ring-2 focus:ring-emerald-500 text-base transition shadow-sm',
                'id': 'trade-status-select',
            }),
            'quantity': forms.NumberInput(attrs={
                'class': 'w-full px-3.5 py-2.5 bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-xl text-zinc-900 dark:text-white font-mono focus:outline-none focus:ring-2 focus:ring-emerald-500 text-base transition calculation-input shadow-sm',
                'placeholder': '100',
                'step': 'any',
                'required': 'required',
            }),
            'entry_price': forms.NumberInput(attrs={
                'class': 'w-full px-3.5 py-2.5 bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-xl text-zinc-900 dark:text-white font-mono focus:outline-none focus:ring-2 focus:ring-emerald-500 text-base transition calculation-input shadow-sm',
                'placeholder': '150.00',
                'step': 'any',
                'required': 'required',
            }),
            'target_price': forms.NumberInput(attrs={
                'class': 'w-full px-3.5 py-2.5 bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-xl text-zinc-900 dark:text-white font-mono focus:outline-none focus:ring-2 focus:ring-emerald-500 text-base transition calculation-input shadow-sm',
                'placeholder': '165.00',
                'step': 'any',
                'required': 'required',
            }),
            'stop_loss': forms.NumberInput(attrs={
                'class': 'w-full px-3.5 py-2.5 bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-xl text-zinc-900 dark:text-white font-mono focus:outline-none focus:ring-2 focus:ring-emerald-500 text-base transition calculation-input shadow-sm',
                'placeholder': '145.00',
                'step': 'any',
                'required': 'required',
            }),
            'exit_price': forms.NumberInput(attrs={
                'class': 'w-full px-3.5 py-2.5 bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-xl text-zinc-900 dark:text-white font-mono focus:outline-none focus:ring-2 focus:ring-emerald-500 text-base transition calculation-input shadow-sm',
                'placeholder': '162.50',
                'step': 'any',
            }),
            'commission': forms.NumberInput(attrs={
                'class': 'w-full px-3.5 py-2.5 bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-xl text-zinc-900 dark:text-white font-mono focus:outline-none focus:ring-2 focus:ring-emerald-500 text-base transition calculation-input shadow-sm',
                'placeholder': '0.00',
                'step': '0.01',
            }),
            'setup': forms.TextInput(attrs={
                'class': 'w-full px-3.5 py-2.5 bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-xl text-zinc-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-emerald-500 text-base transition shadow-sm',
                'placeholder': 'e.g. Bull Flag Breakout, 9 EMA Pullback',
                'list': 'setup-suggestions',
            }),
            'entry_trigger': forms.TextInput(attrs={
                'class': 'w-full px-3.5 py-2.5 bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-xl text-zinc-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-emerald-500 text-base transition shadow-sm',
                'placeholder': 'e.g. 5m Candle Close above resistance',
                'list': 'entry-trigger-suggestions',
            }),
            'exit_trigger': forms.TextInput(attrs={
                'class': 'w-full px-3.5 py-2.5 bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-xl text-zinc-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-emerald-500 text-base transition shadow-sm',
                'placeholder': 'e.g. Take Profit Hit, Trailing Stop, EOD',
                'list': 'exit-trigger-suggestions',
            }),
            'notes': forms.Textarea(attrs={
                'class': 'w-full px-3.5 py-2.5 bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-xl text-zinc-900 dark:text-white placeholder-zinc-400 dark:placeholder-zinc-500 focus:outline-none focus:ring-2 focus:ring-emerald-500 text-base transition resize-y shadow-sm',
                'rows': 3,
                'placeholder': 'Trade thesis, market context, what went well, lessons learned...',
            }),
            'emotion': forms.Select(attrs={
                'class': 'w-full px-3.5 py-2.5 bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-xl text-zinc-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-emerald-500 text-base transition shadow-sm',
            }),
            'execution_rating': forms.HiddenInput(attrs={
                'id': 'execution-rating-input',
                'value': '5',
            }),
            'screenshot': forms.FileInput(attrs={
                'class': 'w-full text-sm text-zinc-500 dark:text-zinc-400 file:mr-3 file:py-2.5 file:px-4 file:rounded-xl file:border-0 file:text-sm file:font-semibold file:bg-zinc-100 dark:file:bg-zinc-800 file:text-emerald-600 dark:file:text-emerald-400 hover:file:bg-zinc-200 dark:hover:file:bg-zinc-700 file:cursor-pointer cursor-pointer',
                'accept': 'image/*',
                'id': 'trade-screenshot-input',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk and not self.initial.get('entry_date'):
            self.initial['entry_date'] = timezone.now().strftime('%Y-%m-%dT%H:%M')
        elif self.instance.pk and self.instance.entry_date:
            self.initial['entry_date'] = self.instance.entry_date.strftime('%Y-%m-%dT%H:%M')
        if self.instance.pk and self.instance.exit_date:
            self.initial['exit_date'] = self.instance.exit_date.strftime('%Y-%m-%dT%H:%M')
        if not self.instance.pk and not self.initial.get('commission'):
            self.initial['commission'] = Decimal('0.00')

    def clean_ticker(self):
        ticker = self.cleaned_data.get('ticker')
        if ticker:
            return ticker.upper().strip()
        return ticker

    def clean_entry_date(self):
        entry_date = self.cleaned_data.get('entry_date')
        if not entry_date:
            if self.instance and self.instance.pk and self.instance.entry_date:
                return self.instance.entry_date
            return timezone.now()
        return entry_date

    def clean(self):
        cleaned_data = super().clean()
        status = cleaned_data.get('status')
        entry_price = cleaned_data.get('entry_price')
        stop_loss = cleaned_data.get('stop_loss')
        target_price = cleaned_data.get('target_price')
        quantity = cleaned_data.get('quantity')
        exit_price = cleaned_data.get('exit_price')

        if quantity is not None and quantity <= Decimal('0'):
            self.add_error('quantity', 'Quantity must be greater than zero.')

        if entry_price is not None and entry_price <= Decimal('0'):
            self.add_error('entry_price', 'Entry price must be greater than zero.')

        if entry_price and stop_loss:
            if stop_loss >= entry_price:
                self.add_error('stop_loss', 'For long positions, Stop Loss must be below Entry Price.')

        if entry_price and target_price:
            if target_price <= entry_price:
                self.add_error('target_price', 'Target Price must be above Entry Price.')

        if status == 'CLOSED' and exit_price is None:
            self.add_error('exit_price', 'Exit Price is required when trade status is Closed.')

        return cleaned_data


class AccountSettingsForm(forms.ModelForm):
    class Meta:
        model = AccountSettings
        fields = ['initial_balance', 'currency_symbol']
        widgets = {
            'initial_balance': forms.NumberInput(attrs={
                'class': 'w-full px-3.5 py-2.5 bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-xl text-zinc-900 dark:text-white font-mono focus:outline-none focus:ring-2 focus:ring-emerald-500 text-base shadow-sm',
                'step': '0.01',
                'min': '1',
            }),
            'currency_symbol': forms.TextInput(attrs={
                'class': 'w-full px-3.5 py-2.5 bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-xl text-zinc-900 dark:text-white font-mono focus:outline-none focus:ring-2 focus:ring-emerald-500 text-base shadow-sm',
                'placeholder': '$',
                'maxlength': '5',
            }),
        }


class UserProfileForm(forms.Form):
    email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={
            'class': 'w-full px-3.5 py-2.5 bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-xl text-zinc-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-emerald-500 text-base shadow-sm',
            'placeholder': 'your-backup-email@domain.com',
        }),
        help_text="Used for password resets and backup account recovery."
    )


from django.contrib.auth.forms import PasswordChangeForm

class CustomPasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            field.widget.attrs.update({
                'class': 'w-full px-3.5 py-2.5 bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 rounded-xl text-zinc-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-emerald-500 text-base shadow-sm',
                'placeholder': '••••••••',
            })

