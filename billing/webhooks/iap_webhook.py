from django.utils import timezone
from rest_framework.decorators import api_view
from rest_framework.response import Response
from datetime import datetime, timezone as dt_timezone
from django.views.decorators.csrf import csrf_exempt

from accounts.models import CustomUser
from billing.models import Subscription, SubscriptionPlan
from billing.utils import send_invoice_email


def ms_to_dt(ms):
    """Convert milliseconds to datetime with UTC timezone."""
    if not ms or ms <= 0:
        return None
    return datetime.fromtimestamp(ms / 1000, tz=dt_timezone.utc)


@csrf_exempt
@api_view(["POST"])
def iap_webhook(request):
    """
    Handle Apple & Google In-App Purchase webhooks:
    - INITIAL_PURCHASE / RENEWAL: Activate or renew subscription
    - CANCELLATION: Set auto_renew = False
    - EXPIRATION: Deactivate subscription
    - REFUND: Deactivate subscription & set end_date to now
    """
    try:
        payload = request.data
        event = payload.get("event", {})
        event_id = event.get("id") or event.get("transaction_id")
        event_type = event.get("type")
        store = (event.get("store") or "").upper()
        user_id = event.get("app_user_id")
        product_id = event.get("new_product_id") or event.get("product_id")

        # Ignore irrelevant events
        if event_type in [None, "TRANSFER", "BILLING_ISSUE", "GRACE_PERIOD", "BILLING_RECOVERED"]:
            return Response({"status": "ignored"}, status=200)

        # Get subscription plan
        try:
            if store in ["APP_STORE", "APPLE"]:
                plan = SubscriptionPlan.objects.get(apple_product_id=product_id)
            elif store in ["PLAY_STORE", "GOOGLE_PLAY", "GOOGLE"]:
                plan = SubscriptionPlan.objects.get(google_product_id=product_id)
            else:
                return Response({"error": "Unknown store"}, status=400)
        except SubscriptionPlan.DoesNotExist:
            return Response({"error": "Plan not found"}, status=400)

        # Identify user
        user = CustomUser.objects.filter(id=user_id).first()
        if not user:
            return Response({"error": "User not found"}, status=400)

        # Duplicate event check
        if event_id and Subscription.objects.filter(user=user, last_event_id=event_id).exists():
            return Response({"status": "duplicate"}, status=200)

        # Common timestamps
        purchased_at = ms_to_dt(event.get("purchased_at_ms")) or timezone.now()
        days = 30 if plan.duration_type == "monthly" else 180 if plan.duration_type == "half_yearly" else 365
        expires_at = ms_to_dt(event.get("expiration_at_ms")) or (purchased_at + timezone.timedelta(days=days))

        # Deactivate existing active subscriptions
        Subscription.objects.filter(user=user, is_active=True).update(is_active=False, status="expired", auto_renew=False)

        # Create new subscription record
        if store in ["APP_STORE", "APPLE"]:
            print("Creating Apple subscription for user:", user_id, "with product:", product_id)
            sub = Subscription.objects.create(
                user=user,
                provider="apple",
                plan=plan,
                status="premium",
                apple_original_transaction_id=event.get("original_transaction_id"),
                apple_receipt=payload.get("receipt"),
                start_date=purchased_at,
                end_date=expires_at,
            )
        else:
            sub = Subscription.objects.create(
                user=user,
                provider="google",
                plan=plan,
                status="premium",
                google_purchase_token=event.get("original_transaction_id"),
                google_order_id=event.get("order_id"),
                start_date=purchased_at,
                end_date=expires_at,
            )

        # Handle event types
        if event_type in ["INITIAL_PURCHASE", "RENEWAL", "UNCANCELLATION", "SUBSCRIPTION_EXTENDED", "SUBSCRIPTION_RESTARTED", "INTERACTIVE_RENEWAL", "DID_CHANGE_RENEWAL_PREF", "PRODUCT_CHANGE"]:
            print(f"Processing {event_type} for user {user_id} - activating subscription")
            sub.status = "premium"
            sub.is_active = True
            sub.auto_renew = True
            sub.end_date = expires_at

        elif event_type in ["CANCELLATION", "SUBSCRIPTION_PAUSED"]:
            print(f"Processing {event_type} for user {user_id} - deactivating subscription")
            sub.auto_renew = False
            sub.is_active = True  # still active until end_date

        elif event_type == "EXPIRATION":
            print(f"Processing {event_type} for user {user_id} - expiring subscription")
            if expires_at < timezone.now():
                sub.status = "expired"
                sub.is_active = False
                sub.auto_renew = False
                sub.end_date = expires_at

        elif event_type in ["REFUND", "REFUND_REVERSED", "REVOKE"]:
            print(f"Processing {event_type} for user {user_id} - refunding subscription")
            sub.status = "refunded"
            sub.is_active = False
            sub.auto_renew = False
            sub.end_date = timezone.now()

        elif event_type == "DID_CHANGE_RENEWAL_STATUS":
            print(f"Processing {event_type} for user {user_id} - changing renewal status")
            sub.auto_renew = event.get("auto_renew_status", False)

        # Update subscription metadata
        sub.price = plan.price
        sub.duration_type = plan.duration_type
        sub.duration_days = days
        sub.last_event_id = event_id
        sub.save()

        # Optional: send invoice email for purchases/renewals
        if event_type in ["INITIAL_PURCHASE", "RENEWAL"]:
            try:
                send_invoice_email(user, {"user": user, "subscription": sub}, type="subscription")
            except Exception:
                pass

        return Response({"status": "processed"}, status=200)

    except Exception as e:
        print("IAP WEBHOOK ERROR:", str(e))
        return Response({"error": "webhook_failed"}, status=500)