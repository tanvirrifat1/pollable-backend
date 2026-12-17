from django.utils import timezone
from django.http import HttpResponse
from django.urls import reverse
import os

from billing.stripe_activation import activate_from_checkout_session
from billing.boost_activation import activate_boost_from_session

from rest_framework.decorators import APIView, api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.conf import settings
from billing.models import Subscription
from billing.serializers import SubscriptionPlanSerializer, SubscriptionSerializer
from .models import SubscriptionPlan
import stripe


from votely_backend.api.response import ApiResponse

stripe.api_key = os.getenv("STRIPE_SECRET_KEY")


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def checkout_stripe(request):
    """
    Create Stripe subscription checkout session for a user plan.
    User sends 'plan_id' and 'billing_type' (monthly or yearly).
    """
    user = request.user
    plan_id = request.data.get('plan_id')
    billing_type = request.data.get('billing_type', 'monthly')  # Default to monthly
    
    if not plan_id:
        return ApiResponse.error(message="plan_id is required", status_code=400)
    
    if billing_type not in ['monthly', 'yearly']:
        return ApiResponse.error(message="billing_type must be 'monthly' or 'yearly'", status_code=400)
    
    # Prevent multiple active Stripe subscriptions for the same user
    existing = Subscription.objects.filter(
            user=user,
            is_active=True,
            status="premium",
            end_date__gt=timezone.now()
        ).order_by("-end_date").first()
    if existing and existing.stripe_subscription_id:
        if existing.provider != "stripe":
            return ApiResponse.error(message="You already have an active subscription through a different provider. Please cancel it before subscribing with Stripe.", status_code=400)
        else:
            return ApiResponse.error(message="You already have an active Stripe subscription. Please cancel it before creating a new one.", status_code=400)



    try:
        plan = SubscriptionPlan.objects.get(id=plan_id)
    except SubscriptionPlan.DoesNotExist:
        return ApiResponse.error(message="Invalid plan_id", status_code=400)
    
    # Select price based on billing type
    if billing_type == 'monthly':
        price = plan.monthly_price or plan.price  # Fallback to old price field
        interval = "month"
        duration_days = 30
    else:
        price = plan.yearly_price or plan.price  # Fallback to old price field
        interval = "year"
        duration_days = 365
    
    if not price:
        return ApiResponse.error(message="Pricing not available for this plan and billing type", status_code=400)

    # The mobile app has no web page to return to: send it to a backend page
    # that confirms the payment with Stripe and tells the user to go back.
    if request.data.get('return_to') == 'app':
        return_base = settings.BASE_URL.rstrip('/') + reverse('stripe-return')
        success_url = return_base + "?session_id={CHECKOUT_SESSION_ID}"
        cancel_url = return_base + "?cancelled=1"
    elif request.data.get('return_to') == 'web' and _trusted_web_origin(request):
        # The web dashboard confirms the payment itself (POST stripe/confirm/).
        origin = _trusted_web_origin(request)
        success_url = origin + "/upgrade/success?session_id={CHECKOUT_SESSION_ID}"
        cancel_url = origin + "/upgrade?cancelled=1"
    else:
        success_url = settings.FRONTEND_URL + "/subscription-success?session_id={CHECKOUT_SESSION_ID}"
        cancel_url = settings.FRONTEND_URL + "/subscription-cancelled"

    try:
        # ================== CREATE STRIPE CHECKOUT SESSION ==================
        checkout_session = stripe.checkout.Session.create(
            payment_method_types=["card"],
            mode="subscription",
            line_items=[
                {
                    "price_data": {
                        "currency": "usd",
                        "unit_amount": int(price * 100),  # Stripe uses cents
                        "product_data": {
                            "name": f"{plan.name} - {billing_type.capitalize()}",
                        },
                        "recurring": {
                            "interval": interval,
                        },
                    },
                    "quantity": 1,
                }
            ],
            metadata={
                "user_id": user.id,
                "plan_id": plan.id,
                "billing_type": billing_type,
                "duration_days": duration_days
            },
            success_url=success_url,
            cancel_url=cancel_url,
        )
        
        if not Subscription.objects.filter(user=user).exists():
            Subscription.objects.create(
                user=user,
                provider="stripe",
                plan=plan,
                status="free",
                stripe_subscription_id=None,  # Will be set upon webhook confirmation
            )

        return ApiResponse.success(message="Checkout session created successfully", data={"checkout_url": checkout_session.url}, status_code=200)
    
    except Exception as e:
        return ApiResponse.error(message=str(e), status_code=500)
        
   


def _trusted_web_origin(request):
    """The caller's web origin when it is one the API already trusts (CORS), else None."""
    origin = (request.headers.get('Origin') or '').rstrip('/')
    allowed = [o.rstrip('/') for o in getattr(settings, 'CORS_ALLOWED_ORIGINS', [])]
    return origin if origin and origin in allowed else None


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def confirm_stripe_checkout(request):
    """Web dashboard: confirm a finished Checkout session with Stripe and activate
    premium (the webhook may not reach the server, e.g. in local development)."""
    session_id = str(request.data.get('session_id') or '')
    if not session_id.startswith('cs_'):
        return ApiResponse.error(message="A valid session_id is required", status_code=400)
    try:
        session = stripe.checkout.Session.retrieve(session_id)
    except stripe.error.StripeError:
        return ApiResponse.error(message="Checkout session not found", status_code=404)

    if str((session.get('metadata') or {}).get('user_id')) != str(request.user.id):
        return ApiResponse.error(message="This checkout session belongs to another account", status_code=403)

    try:
        subscription, reason = activate_from_checkout_session(session)
    except Exception:
        return ApiResponse.error(message="We couldn't confirm the payment yet. Please try again in a minute.", status_code=502)

    request.user.refresh_from_db()
    activated = reason in ('activated', 'already_active')
    return ApiResponse.success(
        message="You're Premium!" if activated else "Payment not completed",
        data={
            'status': reason,
            'is_premium': request.user.is_premium,
            'subscription': SubscriptionSerializer(subscription, context={'request': request}).data if subscription else None,
        },
    )


_RETURN_PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Pollable</title>
<style>body{{font-family:system-ui,sans-serif;display:flex;min-height:100vh;margin:0;
align-items:center;justify-content:center;background:#f6f8fc;color:#0d1b3e;text-align:center}}
.c{{padding:32px;max-width:340px}}h1{{font-size:22px}}p{{color:#5e677f}}
.b{{display:block;margin-top:28px;padding:16px;border-radius:14px;color:#fff;font-weight:600;
font-size:17px;text-decoration:none;background:linear-gradient(90deg,#4a90e2,#7b3fe4)}}</style></head>
<body><div class="c"><h1>{title}</h1><p>{body}</p>
<a class="b" href="{home_link}">Back to Home</a></div></body></html>"""

# Opens the app on its Home tab (scheme registered in the app's manifest / Info.plist).
_APP_HOME_LINK = "davebarzz://home"


@api_view(['GET'])
@permission_classes([AllowAny])
def stripe_return(request):
    """Page Stripe Checkout returns the app's user to. It confirms the session
    with Stripe itself (the query string is not trusted) and activates premium."""
    def page(title, body, premium=False):
        home_link = _APP_HOME_LINK + ("?premium=1" if premium else "")
        return HttpResponse(_RETURN_PAGE.format(title=title, body=body, home_link=home_link))

    if request.query_params.get('cancelled'):
        return page("Payment cancelled", "No charge was made. You can close this page and go back to the Pollable app.")

    session_id = request.query_params.get('session_id', '')
    if not session_id.startswith('cs_'):
        return page("Something went wrong", "This link is not valid. Go back to the Pollable app.")

    try:
        session = stripe.checkout.Session.retrieve(session_id)
        _, reason = activate_from_checkout_session(session)
    except Exception:
        return page("We are confirming your payment",
                    "This can take a minute. Go back to the Pollable app; your plan updates there.")

    if reason in ('activated', 'already_active'):
        return page("You're Premium!", "Payment received. Go back to the Pollable app to start using Premium.", premium=True)
    return page("Payment not completed", "We could not confirm a payment. Go back to the Pollable app and try again.")


@api_view(['GET'])
@permission_classes([AllowAny])
def stripe_boost_return(request):
    """Page Stripe Checkout returns the app to after paying for a poll boost.
    Confirms the session with Stripe (the query string is not trusted)."""
    def page(title, body):
        return HttpResponse(_RETURN_PAGE.format(title=title, body=body, home_link=_APP_HOME_LINK))

    if request.query_params.get('cancelled'):
        return page("Boost cancelled", "No charge was made. You can go back to the Pollable app.")

    session_id = request.query_params.get('session_id', '')
    if not session_id.startswith('cs_'):
        return page("Something went wrong", "This link is not valid. Go back to the Pollable app.")

    try:
        session = stripe.checkout.Session.retrieve(session_id)
        boost, reason = activate_boost_from_session(session)
    except Exception:
        return page("We are confirming your payment",
                    "This can take a minute. Go back to the Pollable app.")

    if reason in ('activated', 'already_active'):
        until = timezone.localtime(boost.expires_at).strftime('%b %d, %Y')
        return page("Your poll is boosted!", f"More people will see it until {until}.")
    return page("Payment not completed", "We could not confirm a payment. Go back to the Pollable app and try again.")


class SubscriptionView(APIView):
    queryset = Subscription.objects.all()
    serializer_class = SubscriptionSerializer
    permission_classes = [AllowAny]  # Allow anyone, but check auth per action

    def get_queryset(self):
        return Subscription.objects.filter(user=self.request.user)
    
    def get(self, request):
        action = request.query_params.get('action')
        
        # Plans endpoint - allow anyone
        if action == 'plans':
            plans = SubscriptionPlan.objects.all()
            serializer = SubscriptionPlanSerializer(plans, many=True, context={'request': request})
            return ApiResponse.success(message="Subscription plans retrieved", data=serializer.data)
        
        # Other actions require authentication
        if not request.user.is_authenticated:
            return ApiResponse.error(message="Authentication required", status_code=401)
        
        if action == 'current':
            subscription = Subscription.objects.filter(user=request.user).first()
            if subscription:
                serializer = SubscriptionSerializer(subscription, context={'request': request})
                return ApiResponse.success(message="Current subscription retrieved", data=serializer.data)
            else:
                return ApiResponse.error(message="No active subscription found", status_code=404)
        
        elif action == 'history':
            subscriptions = Subscription.objects.filter(user=request.user).order_by('-start_date')
            serializer = SubscriptionSerializer(subscriptions, many=True, context={'request': request})
            return ApiResponse.success(message="Subscription history retrieved", data=serializer.data)
        
        else:
            return ApiResponse.error(message="Invalid action parameter", status_code=400)
        
        
    def post(self, request):
        if not request.user.is_authenticated:
            return ApiResponse.error(
                message="Authentication required",
                status_code=401
            )

        action = request.data.get('action')
        if action not in ('cancel', 'resume'):
            return ApiResponse.error(message="Invalid action parameter", status_code=400)

        # Only a live Stripe premium subscription can be cancelled or resumed
        # (checkout leaves a "free" placeholder row behind that has no Stripe id).
        subscription = Subscription.objects.filter(
            user=request.user,
            is_active=True,
            status="premium",
            provider="stripe",
        ).exclude(stripe_subscription_id__isnull=True).exclude(stripe_subscription_id="").first()

        if not subscription:
            return ApiResponse.error(
                message="No active subscription to cancel" if action == 'cancel' else "No subscription to resume",
                status_code=404
            )

        at_period_end = str(request.data.get('at_period_end', '')).lower() in ('1', 'true', 'yes')

        try:
            if action == 'resume':
                # Undo a cancel_at_period_end cancellation before the period ends.
                stripe.Subscription.modify(subscription.stripe_subscription_id, cancel_at_period_end=False)
                subscription.auto_renew = True
                subscription.save()
                return ApiResponse.success(
                    message="Your subscription will renew again",
                    data=SubscriptionSerializer(subscription, context={'request': request}).data,
                )

            if at_period_end:
                # Keep premium until the paid period ends; Stripe then sends
                # customer.subscription.deleted and the webhook expires it.
                stripe.Subscription.modify(subscription.stripe_subscription_id, cancel_at_period_end=True)
                subscription.auto_renew = False
                subscription.save()
                return ApiResponse.success(
                    message="Subscription canceled. Premium stays active until the end of the billing period.",
                    data=SubscriptionSerializer(subscription, context={'request': request}).data,
                )

            # Immediate cancel (original behaviour, kept for existing clients)
            stripe.Subscription.delete(subscription.stripe_subscription_id)
            subscription.is_active = False
            subscription.status = "canceled"
            subscription.auto_renew = False
            subscription.save()
            return ApiResponse.success(
                message="Subscription canceled successfully"
            )

        except stripe.error.StripeError as e:
            return ApiResponse.error(
                message=str(e),
                status_code=400
            )

        except Exception:
            return ApiResponse.error(
                message="Something went wrong",
                status_code=500
            )
