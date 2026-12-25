"""The trading balance: money sitting in a user's active copy trades, plus the profit
(or minus the loss) those trades have made. It is separate from the account balance
until the copy trade ends, when the whole of it moves across."""
from decimal import Decimal

from django.db import transaction as db_transaction

from .models import CopyTradingSubscription, User

CENT = Decimal('0.01')


def apply_to_trading_balance(user, amount):
    """Add `amount` (negative for a loss) to the user's active copy trades, split in proportion
    to how much is in each. A loss can never take a copy trade below zero. Returns what was
    actually applied (0 if the user has no active copy trade) so the caller can send the rest
    to the account balance. Call inside a transaction."""
    amount = Decimal(amount)
    subs = list(CopyTradingSubscription.objects.select_for_update().filter(user=user, is_active=True).order_by('id'))
    principal = sum((s.amount_invested for s in subs), Decimal('0'))
    if not subs or amount == 0 or principal <= 0:
        return Decimal('0')

    shares = [(amount * s.amount_invested / principal).quantize(CENT) for s in subs]
    shares[-1] += amount - sum(shares, Decimal('0'))  # rounding leftovers

    applied = Decimal('0')
    for sub, share in zip(subs, shares):
        if share < 0:
            share = max(share, -sub.trading_balance)
        sub.total_earned += share
        sub.save(update_fields=['total_earned'])
        applied += share
    return applied


def credit_trade_entry(user, entry):
    """A logged trade lands in the trading balance if the user is copy trading, otherwise in
    the account balance. Remembers the split on the entry so deleting it can undo it."""
    with db_transaction.atomic():
        locked = User.objects.select_for_update().get(pk=user.pk)
        applied = apply_to_trading_balance(locked, entry.net_amount)
        locked.account_balance += entry.net_amount - applied
        locked.total_profit += entry.profit_loss
        locked.save()
        entry.trading_applied = applied
        entry.save(update_fields=['trading_applied'])
    user.refresh_from_db()


def reverse_trade_entry(user, entry):
    """Undo credit_trade_entry. Whatever can't come back out of the trading balance (the copy
    trade has since ended and its money moved to the account balance) comes off the account."""
    with db_transaction.atomic():
        locked = User.objects.select_for_update().get(pk=user.pk)
        undone = apply_to_trading_balance(locked, -entry.trading_applied) if entry.trading_applied else Decimal('0')
        locked.account_balance -= entry.net_amount + undone
        locked.total_profit -= entry.profit_loss
        locked.save()
    user.refresh_from_db()
