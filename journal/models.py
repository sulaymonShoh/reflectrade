from decimal import Decimal
from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User


class AccountSettings(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='account_settings',
        null=True,
        blank=True
    )
    initial_balance = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal('10000.00'),
        help_text="Starting account balance"
    )
    currency_symbol = models.CharField(max_length=5, default='$')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Account Settings"
        verbose_name_plural = "Account Settings"

    def __str__(self):
        user_str = f" for {self.user.username}" if self.user else ""
        return f"Account Settings{user_str} ({self.currency_symbol}{self.initial_balance:,.2f})"

    @classmethod
    def get_settings(cls, user=None):
        if user and user.is_authenticated:
            settings, _ = cls.objects.get_or_create(
                user=user,
                defaults={'initial_balance': Decimal('10000.00'), 'currency_symbol': '$'}
            )
            return settings
        # Fallback for unauthenticated / migrations
        settings = cls.objects.filter(user__isnull=True).first()
        if not settings:
            settings, _ = cls.objects.get_or_create(
                id=1,
                defaults={'initial_balance': Decimal('10000.00'), 'currency_symbol': '$'}
            )
        return settings


class Trade(models.Model):
    STATUS_CHOICES = [
        ('CLOSED', 'Closed'),
        ('OPEN', 'Open'),
        ('CANCELLED', 'Cancelled / Missed'),
    ]

    EMOTION_CHOICES = [
        ('Disciplined', '🎯 Disciplined'),
        ('Calm', '🧘 Calm / Focused'),
        ('Confident', '💪 Confident'),
        ('FOMO', '⚡ FOMO'),
        ('Greedy', '🤑 Greedy'),
        ('Anxious', '😰 Anxious / Hesitant'),
        ('Revenge', '😡 Revenge / Impulsive'),
    ]

    # User Scoping (Multi-tenant)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='trades',
        null=True,
        blank=True,
        db_index=True
    )

    # Core Trading Fields (Long-only)
    ticker = models.CharField(max_length=20, db_index=True)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='CLOSED', db_index=True)
    entry_date = models.DateTimeField(default=timezone.now, db_index=True)
    exit_date = models.DateTimeField(null=True, blank=True)
    quantity = models.DecimalField(max_digits=14, decimal_places=4, help_text="Number of shares, contracts, or units")
    entry_price = models.DecimalField(max_digits=14, decimal_places=4)
    target_price = models.DecimalField(max_digits=14, decimal_places=4, help_text="Take-Profit target")
    stop_loss = models.DecimalField(max_digits=14, decimal_places=4, help_text="Stop-loss price level")
    exit_price = models.DecimalField(max_digits=14, decimal_places=4, null=True, blank=True)
    commission = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), help_text="Fees and commissions")

    # Psychological & Contextual Fields (Optional)
    setup = models.CharField(
        max_length=100,
        blank=True,
        help_text="e.g., Breakout, Pullback, Mean Reversion, Liquidity Sweep, Range, Trend Following"
    )
    entry_trigger = models.CharField(
        max_length=100,
        blank=True,
        help_text="e.g., 5m Candle Close, Rejection Wick, VWAP Cross, Volume Breakout, Market Order"
    )
    exit_trigger = models.CharField(
        max_length=100,
        blank=True,
        help_text="e.g., Target Hit, Stop Hit, Trailing Stop, Manual Discretionary Exit, EOD Close"
    )
    notes = models.TextField(blank=True, help_text="Trade thesis, execution thoughts, lessons learned")
    emotion = models.CharField(max_length=50, choices=EMOTION_CHOICES, blank=True)
    execution_rating = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        default=5,
        help_text="Execution rating from 1 to 5 stars"
    )
    screenshot = models.ImageField(upload_to='trade_screenshots/', blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-entry_date', '-id']

    def __str__(self):
        return f"{self.ticker} | {self.status} | Entry: {self.entry_price} | Qty: {self.quantity}"

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.ticker:
            self.ticker = self.ticker.upper().strip()
        if self.status == 'CLOSED' and self.exit_price is None:
            raise ValidationError({'exit_price': 'Exit price is required for closed trades.'})

    # Computed Properties
    @property
    def is_closed(self):
        return self.status == 'CLOSED' and self.exit_price is not None

    @property
    def is_open(self):
        return self.status == 'OPEN'

    @property
    def is_cancelled(self):
        return self.status == 'CANCELLED'

    @property
    def position_size_value(self):
        if self.entry_price is not None and self.quantity is not None:
            return self.entry_price * self.quantity
        return Decimal('0.00')

    @property
    def pnl(self):
        """Calculates realized net P&L for long trade: (Exit - Entry) * Qty - Commission"""
        if self.is_closed:
            gross = (self.exit_price - self.entry_price) * self.quantity
            return gross - (self.commission or Decimal('0.00'))
        return Decimal('0.00')

    @property
    def pnl_percent(self):
        """Percentage return based on total position value"""
        if self.is_closed and self.position_size_value > Decimal('0'):
            return (self.pnl / self.position_size_value) * Decimal('100.0')
        return Decimal('0.00')

    @property
    def risk_amount(self):
        """Calculates total dollar risk: (Entry - Stop Loss) * Qty"""
        if self.entry_price is not None and self.stop_loss is not None and self.quantity is not None:
            price_risk = max(Decimal('0.00'), self.entry_price - self.stop_loss)
            return price_risk * self.quantity
        return Decimal('0.00')

    def get_risk_percent(self, balance=None):
        """Percentage of balance risked on this trade"""
        if balance is None or balance <= Decimal('0'):
            settings = AccountSettings.get_settings(self.user)
            balance = settings.initial_balance
        if balance > Decimal('0') and self.risk_amount > Decimal('0'):
            return (self.risk_amount / balance) * Decimal('100.0')
        return Decimal('0.00')

    @property
    def risk_percent(self):
        return self.get_risk_percent()

    @property
    def planned_rr(self):
        """Planned Risk-to-Reward Ratio: (Target - Entry) / (Entry - Stop Loss)"""
        if self.entry_price is not None and self.target_price is not None and self.stop_loss is not None:
            risk_per_unit = self.entry_price - self.stop_loss
            reward_per_unit = self.target_price - self.entry_price
            if risk_per_unit > Decimal('0'):
                return reward_per_unit / risk_per_unit
        return Decimal('0.00')

    @property
    def realized_rr(self):
        """Realized R-Multiple: Net PnL / Dollar Risk"""
        if self.is_closed and self.risk_amount > Decimal('0'):
            return self.pnl / self.risk_amount
        return Decimal('0.00')

    @property
    def is_winner(self):
        return self.is_closed and self.pnl > Decimal('0.00')

    @property
    def is_loser(self):
        return self.is_closed and self.pnl < Decimal('0.00')

    @property
    def is_breakeven(self):
        return self.is_closed and self.pnl == Decimal('0.00')
