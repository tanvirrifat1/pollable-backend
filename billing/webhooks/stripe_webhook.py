from django.views.decorators.csrf import csrf_exempt
from rest_framework.decorators import api_view, renderer_classes
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response
from django.utils import timezone
from django.utils.timezone import make_aware
from datetime import datetime
import stripe, os, traceback
from dotenv import load_dotenv
load_dotenv()

from accounts.models import CustomUser
from billing.models import Subscription, SubscriptionPlan, Refund
from billing.utils import send_invoice_email, save_payment_history
from billing.stripe_activation import activate_from_checkout_session
from accounts.models import ActivityLog

stripe.api_key = os.getenv("STRIPE_SECRET_KEY")
endpoint_secret = os.getenv("STRIPE_WEBHOOK_SECRET")


@csrf_exempt
@api_view(['POST'])
@renderer_classes([JSONRenderer])
def stripe_webhook(request):
    """
    Stripe Webhook to handle:
    - checkout.session.completed (new subscription)
    - invoice.payment_succeeded (renewals)
    - charge.refunded
    - customer.subscription.updated
    - customer.subscription.deleted
    - invoice.payment_failed
    """
    payload = request.body
    sig_header = request.META.get("HTTP_STRIPE_SIGNATURE")

    if not sig_header:
        return Response({"status": "success"}, status=200)

    # Verify Stripe signature
    try:
        event = stripe.Webhook.construct_event(payload, sig_header, endpoint_secret)
        event_type = event.get("type")
    except stripe.error.SignatureVerificationError:
        return Response({"status": "success"}, status=200)
    except Exception:
        return Response({"status": "success"}, status=200)

    try:
        # ------------------- 1. New subscription -------------------
        if event_type == "checkout.session.completed":
            session = event["data"]["object"]
            event_id = event.get("id")
            if event_id and Subscription.objects.filter(last_event_id=event_id, provider="stripe").exists():
                return Response({"status": "duplicate"}, status=200)
            try:
                _, reason = activate_from_checkout_session(session, event_id=event_id)
                print(f"checkout.session.completed: {reason}")
            except Exception:
                traceback.print_exc()
            return Response({"status": "success"}, status=200)

        # ------------------- 2. Payment succeeded (renewals) -------------------
        elif event_type == "invoice.payment_succeeded":
            print("Processing invoice.payment_succeeded event")
            invoice_data = event.get("data", {}).get("object", {})
            subscription_id = invoice_data.get("subscription")
            payment_intent_id = invoice_data.get("payment_intent")
            event_id = event.get("id")

            if not subscription_id:
                return Response({"status": "success"}, status=200)

            if event_id and Subscription.objects.filter(last_event_id=event_id, provider="stripe").exists():
                return Response({"status": "duplicate"}, status=200)

            old_subscription = Subscription.objects.filter(stripe_subscription_id=subscription_id, provider="stripe", is_active=True).order_by("-end_date").first()
            if not old_subscription:
                return Response({"status": "success"}, status=200)

            old_subscription.status = "expired"
            old_subscription.is_active = False
            old_subscription.auto_renew = False
            old_subscription.save()

            subscription = Subscription.objects.create(
                user=old_subscription.user,
                plan=old_subscription.plan,
                provider="stripe",
                stripe_subscription_id=subscription_id,
                payment_intent_id=payment_intent_id,
                status="premium",
                price=old_subscription.plan.price if old_subscription.plan else 0,
                duration_days=old_subscription.plan.duration_days if old_subscription.plan else 30,
                duration_type=old_subscription.plan.duration_type if old_subscription.plan else "monthly",
                start_date=timezone.now(),
                end_date=timezone.now() + timezone.timedelta(days=old_subscription.plan.duration_days if old_subscription.plan else 30),
                last_event_id=event_id,
                is_active=True,
                auto_renew=True
            )

            # Log renewal
            ActivityLog.objects.create(
                user=subscription.user,
                action=f"Subscription renewed for plan {subscription.plan.name if subscription.plan else 'Plan'}",
                action_type='renewal'
            )

            # Save payment history
            try:
                save_payment_history(subscription)
            except Exception:
                pass

            return Response({"status": "success"}, status=200)

        # ------------------- 3. Refunds -------------------
        elif event_type == "charge.refunded":
            print("Processing charge.refunded event")
            charge = event.get("data", {}).get("object", {})
            payment_intent = charge.get("payment_intent")
            refund_id = charge.get("refund")
            event_id = event.get("id")

            if not payment_intent:
                return Response({"status": "success"}, status=200)

            if event_id and Subscription.objects.filter(last_event_id=event_id, provider="stripe").exists():
                return Response({"status": "duplicate"}, status=200)

            # Update Refund record
            Refund.objects.filter(payment_intent_id=payment_intent, status="requested").update(
                status="refunded",
                approved_at=timezone.now(),
                stripe_refund_id=refund_id
            )

            # Deactivate subscription
            subscription = Subscription.objects.filter(payment_intent_id=payment_intent, provider="stripe", is_active=True).order_by("-end_date").first()
            if subscription:
                subscription.is_active = False
                subscription.status = "refunded"
                subscription.auto_renew = False
                subscription.save()

            return Response({"status": "success"}, status=200)

        # ------------------- 4. Subscription updated -------------------
        elif event_type == "customer.subscription.updated":
            
            stripe_sub = event.get("data", {}).get("object", {})
            subscription_id = stripe_sub.get("id")
            cancel_at_period_end = stripe_sub.get("cancel_at_period_end")
            sub_status = stripe_sub.get("status")
            event_id = event.get("id")

            if not subscription_id:
                return Response({"status": "success"}, status=200)

            if event_id and Subscription.objects.filter(last_event_id=event_id, provider="stripe").exists():
                return Response({"status": "duplicate"}, status=200)

            subscription = Subscription.objects.filter(stripe_subscription_id=subscription_id, provider="stripe", is_active=True).first()
            if subscription:
                # Sync dates
                if stripe_sub.get('items', {}).get('data'):
                    current_period_start = stripe_sub['items']['data'][0].get('current_period_start')
                    subscription.start_date = make_aware(datetime.fromtimestamp(current_period_start)) if current_period_start else subscription.start_date

                if cancel_at_period_end:
                    subscription.auto_renew = False

                if sub_status == "active":
                    subscription.is_active = True
                    subscription.status = "premium"
                elif sub_status in ["canceled", "unpaid", "past_due"]:
                    subscription.is_active = False
                    subscription.status = "expired"

                subscription.save()

            return Response({"status": "success"}, status=200)

        # ------------------- 5. Subscription deleted -------------------
        elif event_type == "customer.subscription.deleted":
            stripe_sub = event.get("data", {}).get("object", {})
            subscription_id = stripe_sub.get("id")

            subscription = Subscription.objects.filter(stripe_subscription_id=subscription_id, provider="stripe", is_active=True).first()
            if subscription:
                subscription.is_active = False
                subscription.status = "expired"
                subscription.auto_renew = False
                subscription.save()

            return Response({"status": "success"}, status=200)

        # ------------------- 6. Payment failed -------------------
        elif event_type == "invoice.payment_failed":
            invoice_data = event.get("data", {}).get("object", {})
            subscription_id = invoice_data.get("subscription")
            attempt_count = invoice_data.get("attempt_count")

            subscription = Subscription.objects.filter(stripe_subscription_id=subscription_id, provider="stripe", is_active=True).first()
            if subscription:
                ActivityLog.objects.create(
                    user=subscription.user,
                    action=f"Payment failed for subscription {subscription_id}, attempt {attempt_count}",
                    action_type='payment_failure'
                )

            return Response({"status": "success"}, status=200)

        return Response({"status": "success"}, status=200)

    except Exception:
        traceback.print_exc()
        return Response({"status": "success"}, status=200)