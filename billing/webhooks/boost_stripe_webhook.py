

from rest_framework.decorators import api_view, renderer_classes
from rest_framework.renderers import JSONRenderer
from django.views.decorators.csrf import csrf_exempt
import stripe
from rest_framework.response import Response
import os
from django.db import transaction
from billing.boost_activation import activate_boost_from_session
from billing.serializers import PollBoostSerializer
from django.utils import timezone
from rest_framework import status
from votely_backend.api.response import ApiResponse

stripe.api_key = os.getenv("STRIPE_SECRET_KEY")
endpoint_secret = os.getenv("STRIPE_WEBHOOK_SECRET_BOOST")


@csrf_exempt
@api_view(['POST'])
@renderer_classes([JSONRenderer])
def stripe_boost_webhook(request):
    """Handle Stripe webhook boost purchases.
    """

    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
    event = None

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, endpoint_secret
        )
    except ValueError as e:
        # Invalid payload
        return Response(status=400)
    except stripe.error.SignatureVerificationError as e:
        # Invalid signature
        return Response(status=400)

    # Handle the checkout.session.completed event
    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']
        boost, reason = activate_boost_from_session(session)
        print("Boost webhook:", reason, "poll", (session.get('metadata') or {}).get('poll_id'))
        return Response({"status": reason}, status=200)

    return Response({"status": "ignored"}, status=200)
