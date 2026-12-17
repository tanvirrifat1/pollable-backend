"""Turn a paid Stripe Checkout session into an active premium subscription.

Used by the Stripe webhook (checkout.session.completed) and by the page Stripe
returns the app to after payment, so a payment activates premium even where
the webhook cannot reach the server (local development) or arrives late.
Safe to call more than once for the same session.
"""
from datetime import datetime

import stripe
from django.db import transaction
from django.utils import timezone
from django.utils.timezone import make_aware

from accounts.models import ActivityLog, CustomUser
from billing.models import Subscription, SubscriptionHistory, SubscriptionPlan
from billing.utils import send_invoice_email


def _period_start(stripe_subscription):
    items = (stripe_subscription.get("items") or {}).get("data") or []
    start = items[0].get("current_period_start") if items else None
    start = start or stripe_subscription.get("current_period_start") or stripe_subscription.get("start_date")
    return make_aware(datetime.fromtimestamp(start)) if start else timezone.now()


def activate_from_checkout_session(session, event_id=None):
    """Activate premium for a completed checkout session.

    Returns (subscription, reason). subscription is None when nothing was
    activated; reason says why ("activated", "already_active", "not_paid", ...).
    """
    if session.get("mode") != "subscription":
        return None, "not_subscription"
    if session.get("status") != "complete" or session.get("payment_status") not in ("paid", "no_payment_required"):
        return None, "not_paid"

    metadata = session.get("metadata") or {}
    stripe_subscription_id = session.get("subscription")
    if not metadata.get("user_id") or not stripe_subscription_id:
        return None, "missing_metadata"

    try:
        user = CustomUser.objects.get(id=metadata["user_id"])
        plan = SubscriptionPlan.objects.get(id=metadata.get("plan_id"))
    except (CustomUser.DoesNotExist, SubscriptionPlan.DoesNotExist):
        return None, "unknown_user_or_plan"

    billing_type = metadata.get("billing_type", "monthly")
    duration_days = 365 if billing_type == "yearly" else 30
    price = (plan.yearly_price if billing_type == "yearly" else plan.monthly_price) or plan.price or 0

    stripe_subscription = stripe.Subscription.retrieve(stripe_subscription_id)
    start = _period_start(stripe_subscription)
    end = start + timezone.timedelta(days=duration_days)

    with transaction.atomic():
        subscription = Subscription.objects.select_for_update().filter(user=user).first()
        if (subscription and subscription.stripe_subscription_id == stripe_subscription_id
                and subscription.status == "premium" and subscription.is_active):
            return subscription, "already_active"

        if subscription is None:
            subscription = Subscription(user=user)
        subscription.plan = plan
        subscription.provider = "stripe"
        subscription.stripe_subscription_id = stripe_subscription_id
        subscription.payment_intent_id = session.get("payment_intent")
        subscription.status = "premium"
        subscription.price = price
        subscription.duration_days = duration_days
        subscription.start_date = start
        subscription.end_date = end
        subscription.last_event_id = event_id or subscription.last_event_id
        subscription.is_active = True
        subscription.auto_renew = True
        subscription.save()  # also sets user.is_premium

        SubscriptionHistory.objects.create(
            user=user, plan=plan, stripe_subscription_id=stripe_subscription_id,
            payment_intent_id=session.get("payment_intent"), status="premium",
            price=price, duration_days=duration_days, end_date=end,
            is_active=True, auto_renew=True,
        )
        ActivityLog.objects.create(
            user=user,
            action=f"Subscribed to {plan.name} ({billing_type}) via Stripe",
            action_type="purchase",
        )

    try:
        invoice_id = session.get("invoice")
        if invoice_id:
            send_invoice_email(user, stripe.Invoice.retrieve(invoice_id), subscription, plan)
    except Exception:
        pass

    return subscription, "activated"
