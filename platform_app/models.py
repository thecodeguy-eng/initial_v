from django.db import models
from django.db.models import Q
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator
from decimal import Decimal
import uuid
from django.utils import timezone
from datetime import timedelta
import secrets

from cloudinary.models import CloudinaryField

class User(AbstractUser):
    """Extended User model with additional fields"""
    CURRENCY_CHOICES = [
        ('USD', 'US Dollar'),
        ('EUR', 'Euro'),
        ('GBP', 'British Pound'),
    ]
    
    legal_first_name = models.CharField(max_length=100)
    legal_last_name = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=20)
    country = models.CharField(max_length=100, null=True, blank=True)
    preferred_currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default='USD')
    account_balance = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    total_profit = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    bonus = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    commission = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    trading_count = models.IntegerField(default=0)
    total_deposit = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    total_withdrawal = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    withdrawal_approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'users'
    
    def __str__(self):
        return f"{self.legal_first_name} {self.legal_last_name}"

    @property
    def display_id(self):
        """Customer-facing account ID."""
        return f"TAY{self.id}"


class WalletAddress(models.Model):
    """Company wallet addresses for different cryptocurrencies"""
    CRYPTO_CHOICES = [
        ('BTC', 'Bitcoin'),
        ('ETH', 'Ethereum'),
        ('SOL', 'Solana'),
        ('USDT', 'Tether (Trc)'),
        ('BNB', 'Binance Coin'),
        ('XRP', 'Ripple'),
        ('ADA', 'Cardano'),
        ('DOGE', 'Dogecoin'),
        ('USDC (Sol)', 'usdc (sol)'),
        ('USDC (Eth)', 'usdc (eth)'),
    ]
    
    cryptocurrency = models.CharField(max_length=10, choices=CRYPTO_CHOICES, unique=True)
    wallet_address = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'wallet_addresses'
        verbose_name_plural = 'Wallet Addresses'
    
    def __str__(self):
        return f"{self.cryptocurrency} - {self.wallet_address}"


class TradingBotPlan(models.Model):
    """Trading bot subscription plans"""
    PLAN_CHOICES = [
        ('BASIC', 'Basic'),
        ('INTERMEDIATE', 'Intermediate'),
        ('ADVANCED', 'Advanced'),
        ('PRO', 'Pro'),
    ]
    
    plan_type = models.CharField(max_length=20, choices=PLAN_CHOICES, unique=True)
    price = models.DecimalField(max_digits=20, decimal_places=2, validators=[MinValueValidator(0)])
    daily_profit_percentage = models.DecimalField(max_digits=5, decimal_places=2)
    features = models.JSONField(default=list)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'trading_bot_plans'
    
    def __str__(self):
        return f"{self.plan_type} - ${self.price}"


class UserBotSubscription(models.Model):
    """User's trading bot subscriptions"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bot_subscriptions')
    plan = models.ForeignKey(TradingBotPlan, on_delete=models.CASCADE)
    is_active = models.BooleanField(default=True)
    start_date = models.DateTimeField(auto_now_add=True)
    end_date = models.DateTimeField(null=True, blank=True)
    total_earned = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    
    class Meta:
        db_table = 'user_bot_subscriptions'
    
    def __str__(self):
        return f"{self.user.username} - {self.plan.plan_type}"


class CopyTrader(models.Model):
    """Professional traders available for copy trading"""
    name = models.CharField(max_length=100)
    profile_image = CloudinaryField('trader_profiles', null=True, blank=True)
    country = models.CharField(max_length=100)
    country_flag = models.CharField(max_length=10)  # Country code for flag
    rating = models.DecimalField(max_digits=3, decimal_places=1, validators=[MinValueValidator(0)])
    profit_percentage_per_day = models.DecimalField(max_digits=5, decimal_places=2)
    total_trades = models.IntegerField(default=0)
    followers_count = models.IntegerField(default=0)
    roi = models.DecimalField(max_digits=5, decimal_places=2)
    commission_percentage = models.DecimalField(max_digits=5, decimal_places=2)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'copy_traders'
    
    def __str__(self):
        return self.name


class CopyTraderPlan(models.Model):
    """Tiered subscription plans offered under a specific copy trader."""
    TIER_CHOICES = [
        ('SILVER', 'Silver'),
        ('GOLD', 'Gold'),
        ('PLATINUM', 'Platinum'),
        ('DIAMOND', 'Diamond'),
        ('CUSTOM', 'Custom'),
    ]

    trader = models.ForeignKey(CopyTrader, on_delete=models.CASCADE, related_name='plans')
    tier = models.CharField(max_length=20, choices=TIER_CHOICES)
    name = models.CharField(max_length=100, blank=True,
                             help_text="Optional custom name; defaults to the tier name. Required for a Custom plan.")
    price = models.DecimalField(max_digits=20, decimal_places=2, validators=[MinValueValidator(Decimal('1'))],
                                 help_text="Minimum amount a user must invest to subscribe at this tier")
    commission_percentage = models.DecimalField(max_digits=5, decimal_places=2,
                                                  help_text="Commission charged for this tier (overrides the trader's default)")
    description = models.TextField(blank=True)
    features = models.JSONField(default=list, help_text='List of feature strings, e.g. ["Priority support", "Weekly reports"]')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'copy_trader_plans'
        constraints = [
            # One Silver/Gold/Platinum/Diamond per trader, but any number of Custom plans.
            models.UniqueConstraint(fields=['trader', 'tier'], condition=~Q(tier='CUSTOM'),
                                     name='unique_trader_tier_except_custom')
        ]
        ordering = ['price']

    def __str__(self):
        return f"{self.trader.name} - {self.display_name}"

    @property
    def display_name(self):
        return self.name or self.get_tier_display()


class CopyTradingSubscription(models.Model):
    """User's copy trading subscriptions"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='copy_trading_subs')
    trader = models.ForeignKey(CopyTrader, on_delete=models.CASCADE)
    plan = models.ForeignKey(CopyTraderPlan, on_delete=models.SET_NULL, null=True, blank=True, related_name='subscriptions')
    amount_invested = models.DecimalField(max_digits=20, decimal_places=2)
    commission_paid = models.DecimalField(max_digits=20, decimal_places=2)
    is_active = models.BooleanField(default=True)
    start_date = models.DateTimeField(auto_now_add=True)
    end_date = models.DateTimeField(null=True, blank=True)
    total_earned = models.DecimalField(max_digits=20, decimal_places=2, default=0)

    class Meta:
        db_table = 'copy_trading_subscriptions'

    def __str__(self):
        return f"{self.user.username} copying {self.trader.name}"

    @property
    def trading_balance(self):
        """What this copy trade is worth right now: money put in plus profit (or minus loss), never below zero."""
        return max(self.amount_invested + self.total_earned, Decimal('0'))


class Transaction(models.Model):
    """All user transactions"""
    TRANSACTION_TYPES = [
        ('DEPOSIT', 'Deposit'),
        ('WITHDRAWAL', 'Withdrawal'),
        ('BOT_PURCHASE', 'Trading Bot Purchase'),
        ('COPY_TRADE', 'Copy Trading'),
        ('TRADE', 'Trade'),
        ('SWAP', 'Currency Swap'),
        ('PROFIT', 'Profit'),
        ('COMMISSION', 'Commission'),
        ('BONUS', 'Bonus'),
        ('INVESTMENT', 'Investment Plan'),
        ('REFUND', 'Cancellation Refund'),
    ]
    
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
        ('COMPLETED', 'Completed'),
    ]
    
    transaction_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='transactions')
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    currency = models.CharField(max_length=10, default='USD')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    proof_image = CloudinaryField('payment_proofs', null=True, blank=True)
    blockchain_transaction_id = models.CharField(max_length=255, null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    crypto_currency = models.CharField(max_length=10, null=True, blank=True)
    crypto_amount = models.DecimalField(max_digits=20, decimal_places=8, null=True, blank=True)
    bot_plan = models.ForeignKey('TradingBotPlan', on_delete=models.SET_NULL, null=True, blank=True,
                                  related_name='purchase_transactions',
                                  help_text='Which bot plan this BOT_PURCHASE transaction is for')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'transactions'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.transaction_type} - ${self.amount}"


class Portfolio(models.Model):
    """User's cryptocurrency portfolio"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='portfolio')
    cryptocurrency = models.CharField(max_length=10)
    amount = models.DecimalField(max_digits=20, decimal_places=8, validators=[MinValueValidator(0)])
    average_buy_price = models.DecimalField(max_digits=20, decimal_places=2)
    current_value = models.DecimalField(max_digits=20, decimal_places=2)
    profit_loss = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'portfolio'
        unique_together = ['user', 'cryptocurrency']
    
    def __str__(self):
        return f"{self.user.username} - {self.cryptocurrency}: {self.amount}"


class Trade(models.Model):
    """Individual trades made by users"""
    TRADE_TYPES = [
        ('BUY', 'Buy'),
        ('SELL', 'Sell'),
        ('SWAP', 'Swap'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='trades')
    trade_type = models.CharField(max_length=10, choices=TRADE_TYPES)
    from_currency = models.CharField(max_length=10)
    to_currency = models.CharField(max_length=10)
    from_amount = models.DecimalField(max_digits=20, decimal_places=8)
    to_amount = models.DecimalField(max_digits=20, decimal_places=8)
    exchange_rate = models.DecimalField(max_digits=20, decimal_places=8)
    fee = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    status = models.CharField(max_length=20, default='COMPLETED')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'trades'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.trade_type} {self.from_currency} to {self.to_currency}"


class TradeHistory(models.Model):
    """
    Admin-curated trade log shown on a user's trade history.
    Free-form (not tied to real exchange execution): admin types what was
    traded and the resulting profit/loss and commission, and the user's
    balance updates to match.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='trade_history')
    instrument = models.CharField(max_length=100, help_text='What was traded, e.g. "BTC/USD", "Gold", "Tesla Stock"')
    profit_loss = models.DecimalField(max_digits=20, decimal_places=2,
                                       help_text='Positive for profit, negative for a loss')
    commission = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    notes = models.TextField(blank=True)
    trading_applied = models.DecimalField(max_digits=20, decimal_places=2, default=0,
                                          help_text='Part of the net result that went to the user\'s trading balance (the rest went to the account balance)')
    recorded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name='trade_entries_recorded')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'trade_history'
        ordering = ['-created_at']
        verbose_name_plural = 'Trade history'

    def __str__(self):
        return f"{self.user.username} - {self.instrument} ({'profit' if self.profit_loss >= 0 else 'loss'})"

    @property
    def is_profit(self):
        return self.profit_loss >= 0

    @property
    def net_amount(self):
        """What actually hits the user's balance: profit/loss minus commission."""
        return self.profit_loss - self.commission


class PlatformSettings(models.Model):
    """Global platform settings"""
    maintenance_mode = models.BooleanField(default=False)
    minimum_deposit = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    minimum_withdrawal = models.DecimalField(max_digits=20, decimal_places=2, default=50)
    trading_fee_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0.5)
    withdrawal_fee_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=1)
    referral_bonus_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=5)
    copy_trade_auto_invest = models.BooleanField(
        default=True,
        help_text='When on, clicking a copy trader instantly invests the user\'s full account balance '
                   '(no minimum, no amount entry). When off, users pick a tier plan and type an amount.'
    )
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'platform_settings'
        verbose_name_plural = 'Platform Settings'
    
    def __str__(self):
        return f"Platform Settings - Updated: {self.updated_at}"
    

class SupportChat(models.Model):
    """Support chat sessions"""
    STATUS_CHOICES = [
        ('ACTIVE', 'Active'),
        ('CLOSED', 'Closed'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='support_chats')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ACTIVE')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'support_chats'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Chat #{self.id} - {self.user.username} - {self.status}"


class SupportMessage(models.Model):
    """Individual messages in support chats"""
    SENDER_TYPES = [
        ('USER', 'User'),
        ('SUPPORT', 'Support'),
    ]
    
    chat = models.ForeignKey(SupportChat, on_delete=models.CASCADE, related_name='messages')
    sender_type = models.CharField(max_length=10, choices=SENDER_TYPES)
    sender_name = models.CharField(max_length=100)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'support_messages'
        ordering = ['created_at']
    
    def __str__(self):
        return f"{self.sender_name}: {self.message[:50]}"

class UserActivity(models.Model):
    """Track all user activities and page visits"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='activities', null=True, blank=True)
    session_id = models.CharField(max_length=255, null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    country = models.CharField(max_length=100, null=True, blank=True)
    user_agent = models.TextField(null=True, blank=True)
    page_url = models.CharField(max_length=500)
    page_title = models.CharField(max_length=200, null=True, blank=True)
    action_type = models.CharField(max_length=50, default='PAGE_VIEW')
    timestamp = models.DateTimeField(auto_now_add=True)
    duration = models.IntegerField(null=True, blank=True)
    
    class Meta:
        db_table = 'user_activities'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['-timestamp']),
            models.Index(fields=['user', '-timestamp']),
        ]
    
    def __str__(self):
        username = self.user.username if self.user else 'Anonymous'
        return f"{username} - {self.page_url} - {self.timestamp}"


class AdminUser(models.Model):
    """Custom admin users separate from regular users"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='admin_profile')
    role = models.CharField(max_length=50, choices=[
        ('SUPER_ADMIN', 'Super Admin'),
        ('ADMIN', 'Admin'),
        ('MODERATOR', 'Moderator'),
    ], default='ADMIN')
    permissions = models.JSONField(default=dict)
    last_login = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'admin_users'
    
    def __str__(self):
        return f"{self.user.username} - {self.role}"


class SystemLog(models.Model):
    """System-wide logs for admin monitoring"""
    LOG_LEVELS = [
        ('INFO', 'Info'),
        ('WARNING', 'Warning'),
        ('ERROR', 'Error'),
        ('CRITICAL', 'Critical'),
    ]
    
    level = models.CharField(max_length=20, choices=LOG_LEVELS, default='INFO')
    action = models.CharField(max_length=100)
    description = models.TextField()
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    data = models.JSONField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'system_logs'
        ordering = ['-timestamp']
    
    def __str__(self):
        return f"{self.level} - {self.action} - {self.timestamp}"
    

class PasswordResetCode(models.Model):
    """Password reset codes for users"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reset_codes')
    code = models.CharField(max_length=6)
    email = models.EmailField()
    is_used = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    
    class Meta:
        db_table = 'password_reset_codes'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.email} - {self.code} - {'Used' if self.is_used else 'Active'}"
    
    def is_valid(self):
        return not self.is_used and timezone.now() < self.expires_at
    
    @staticmethod
    def generate_code():
        return f"{secrets.randbelow(1_000_000):06d}"
    
    def save(self, *args, **kwargs):
        if not self.pk:
            if not self.code:
                self.code = self.generate_code()
            if not self.expires_at:
                self.expires_at = timezone.now() + timedelta(minutes=15)
        super().save(*args, **kwargs)


# ── Investment Plans ──────────────────────────────────────────────────────────

class InvestmentPlan(models.Model):
    """
    User-selectable investment plans (like a managed fund / yield product).
    Users invest a lump sum for a fixed duration and earn a guaranteed ROI.
    """
    PLAN_TIER_CHOICES = [
        ('STARTER',  'Starter'),
        ('SILVER',   'Silver'),
        ('GOLD',     'Gold'),
        ('PLATINUM', 'Platinum'),
        ('DIAMOND',  'Diamond'),
    ]

    RISK_LEVEL_CHOICES = [
        ('LOW',    'Low'),
        ('MEDIUM', 'Medium'),
        ('HIGH',   'High'),
    ]

    name            = models.CharField(max_length=100)
    tier            = models.CharField(max_length=20, choices=PLAN_TIER_CHOICES, unique=True)
    description     = models.TextField(blank=True)
    minimum_amount  = models.DecimalField(max_digits=20, decimal_places=2, validators=[MinValueValidator(Decimal('1'))])
    maximum_amount  = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True,
                                          help_text="Leave blank for unlimited")
    roi_percentage  = models.DecimalField(max_digits=6, decimal_places=2,
                                          help_text="Total ROI % paid at end of duration")
    duration_days   = models.PositiveIntegerField(help_text="Plan duration in days")
    risk_level      = models.CharField(max_length=10, choices=RISK_LEVEL_CHOICES, default='MEDIUM')
    features        = models.JSONField(default=list,
                                       help_text='List of feature strings, e.g. ["Daily reports", "Priority support"]')
    is_active       = models.BooleanField(default=True)
    is_featured     = models.BooleanField(default=False, help_text="Highlight this plan on the plans page")
    created_at      = models.DateTimeField(auto_now_add=True)
    updated_at      = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'investment_plans'
        ordering = ['minimum_amount']

    def __str__(self):
        return f"{self.name} ({self.tier}) – {self.roi_percentage}% in {self.duration_days}d"

    @property
    def daily_roi(self):
        """Approximate daily ROI percentage."""
        return round(self.roi_percentage / self.duration_days, 4)

    @property
    def maturity_multiplier(self):
        """Return-on-investment multiplier (e.g. 1.15 for 15% ROI)."""
        return Decimal('1') + (self.roi_percentage / Decimal('100'))


class UserInvestment(models.Model):
    """
    A user's active or completed investment in an InvestmentPlan.
    """
    STATUS_CHOICES = [
        ('ACTIVE',    'Active'),
        ('COMPLETED', 'Completed'),
        ('CANCELLED', 'Cancelled'),
    ]

    user            = models.ForeignKey(User, on_delete=models.CASCADE, related_name='investments')
    plan            = models.ForeignKey(InvestmentPlan, on_delete=models.CASCADE, related_name='subscriptions')
    amount_invested = models.DecimalField(max_digits=20, decimal_places=2)
    expected_return = models.DecimalField(max_digits=20, decimal_places=2)  # amount_invested × maturity_multiplier
    profit_amount   = models.DecimalField(max_digits=20, decimal_places=2)  # expected_return − amount_invested
    status          = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ACTIVE')
    start_date      = models.DateTimeField(auto_now_add=True)
    end_date        = models.DateTimeField()   # start_date + plan.duration_days
    completed_at    = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'user_investments'
        ordering = ['-start_date']

    def __str__(self):
        return f"{self.user.username} – {self.plan.name} – ${self.amount_invested} [{self.status}]"

    @property
    def days_remaining(self):
        if self.status != 'ACTIVE':
            return 0
        delta = self.end_date - timezone.now()
        return max(0, delta.days)

    @property
    def progress_percentage(self):
        """How far through the plan the user is (0-100)."""
        total = (self.end_date - self.start_date).days or 1
        elapsed = (timezone.now() - self.start_date).days
        return min(100, max(0, int(elapsed / total * 100)))

class CancellationRequest(models.Model):
    """A user's request to stop a copy trade or cancel an investment.
    Nothing changes until an admin approves it; approval refunds the principal."""
    KIND_CHOICES = [
        ('COPY_TRADE', 'Copy Trading'),
        ('INVESTMENT', 'Investment Plan'),
    ]
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='cancellation_requests')
    kind = models.CharField(max_length=20, choices=KIND_CHOICES)
    copy_subscription = models.ForeignKey(CopyTradingSubscription, on_delete=models.CASCADE,
                                          null=True, blank=True, related_name='cancellation_requests')
    investment = models.ForeignKey(UserInvestment, on_delete=models.CASCADE,
                                   null=True, blank=True, related_name='cancellation_requests')
    amount = models.DecimalField(max_digits=20, decimal_places=2, help_text='Principal refunded if approved')
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name='reviewed_cancellations')
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'cancellation_requests'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - cancel {self.get_kind_display()} [{self.status}]"

    @property
    def target_name(self):
        if self.kind == 'COPY_TRADE' and self.copy_subscription:
            return self.copy_subscription.trader.name
        if self.kind == 'INVESTMENT' and self.investment:
            return self.investment.plan.name
        return '-'
