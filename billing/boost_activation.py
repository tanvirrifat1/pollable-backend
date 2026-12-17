"""Poll boost pricing and activation.

Prices live here, on the server: the amount charged never comes from the
client. A boost is activated from a paid Stripe Checkout session, either by the
boost webhook or by the page Stripe returns the app to after payment (so it
also works where the webhook cannot reach the server). Safe to call more than
once for the same session.
"""
from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from billing.models import PollBoost
from polls.models import Poll

# duration in days -> price in USD
BOOST_PRICES = {
    1: Decimal("5.00"),
    2: Decimal("8.00"),
    3: Decimal("12.00"),
    5: Decimal("18.00"),
    7: Decimal("22.00"),
    10: Decimal("28.00"),
    15: Decimal("40.00"),
}


def boost_plans():
    return [
        {"duration_days": days, "price": f"{price:.2f}", "currency": "usd"}
        for days, price in sorted(BOOST_PRICES.items())
    ]


def boost_price(duration_days):
    """Price for a duration, or None when the duration is not offered."""
    try:
        return BOOST_PRICES.get(int(duration_days))
    except (TypeError, ValueError):
        return None


def activate_boost_from_session(session):
    """Activate (or extend) a poll boost for a completed checkout session.

    Returns (boost, reason). boost is None when nothing was activated; reason
    is one of: activated, already_active, not_paid, invalid.
    """
    if session.get("mode") != "payment" or session.get("status") != "complete":
        return None, "not_paid"
    if session.get("payment_status") not in ("paid", "no_payment_required"):
        return None, "not_paid"

    metadata = session.get("metadata") or {}
    if metadata.get("type") != "poll_boost":
        return None, "invalid"
    try:
        poll_id = int(metadata["poll_id"])
        user_id = int(metadata["user_id"])
        duration_days = int(metadata["duration_days"])
    except (KeyError, TypeError, ValueError):
        return None, "invalid"

    price = boost_price(duration_days)
    if price is None or session.get("amount_total") != int(price * 100):
        return None, "invalid"

    session_id = session.get("id")
    with transaction.atomic():
        poll = Poll.objects.select_for_update().filter(id=poll_id, user_id=user_id).first()
        if poll is None:
            return None, "invalid"

        boost = PollBoost.objects.filter(poll=poll).first()
        if boost and session_id and boost.stripe_session_id == session_id:
            return boost, "already_active"

        now = timezone.now()
        # Buying again while a boost runs extends it instead of resetting it.
        start = boost.expires_at if boost and boost.is_active() else now
        expires_at = start + timedelta(days=duration_days)

        if boost is None:
            boost = PollBoost(poll=poll)
        boost.user_id = user_id
        boost.boost_duration_days = duration_days
        boost.status = "active"
        boost.expires_at = expires_at
        boost.stripe_session_id = session_id
        boost.save()

    return boost, "activated"
