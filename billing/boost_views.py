import os

from dotenv import load_dotenv
from rest_framework import status
from rest_framework.decorators import APIView, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.urls import reverse
from django.shortcuts import get_object_or_404
from django.db import transaction
from django.conf import settings

from votely_backend.api.response import ApiResponse
from polls.models import Poll
from .models import PollBoost
from .serializers import PollBoostSerializer
from .boost_activation import BOOST_PRICES, boost_plans, boost_price
from django.utils import timezone
import stripe

load_dotenv()  # Load environment variables from .env file





class BoostPlansView(APIView):
    """Durations and prices a poll can be boosted for (prices are set here, server side)."""
    permission_classes = [AllowAny]

    def get(self, request):
        return ApiResponse.success(data=boost_plans(), message="Boost plans retrieved", status_code=status.HTTP_200_OK)


class BoostPollView(APIView):
    """Boost a poll to increase visibility"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """Start a Stripe Checkout for boosting a poll.

        The price is taken from BOOST_PRICES for the requested duration; any
        price sent by the client is ignored. The boost is activated only after
        Stripe confirms payment (return page or webhook).
        """
        poll_id = request.data.get('poll_id')
        duration_days = request.data.get('duration_days', 7)

        if not poll_id:
            return ApiResponse.error(
                message="poll_id is required",
                status_code=status.HTTP_400_BAD_REQUEST
            )

        price = boost_price(duration_days)
        if price is None:
            return ApiResponse.error(
                message="Unsupported boost duration",
                details={"allowed_durations": sorted(BOOST_PRICES)},
                status_code=status.HTTP_400_BAD_REQUEST
            )
        duration_days = int(duration_days)

        # Validate poll exists and user owns it
        poll = get_object_or_404(Poll, id=poll_id)

        if poll.user != request.user:
            return ApiResponse.error(
                message="You can only boost your own polls",
                status_code=status.HTTP_403_FORBIDDEN
            )
        if poll.is_draft:
            return ApiResponse.error(
                message="Publish the poll before boosting it",
                status_code=status.HTTP_400_BAD_REQUEST
            )

        stripe.api_key = os.getenv('STRIPE_SECRET_KEY')

        if request.data.get('return_to') == 'app':
            # The app has no web page to return to: a backend page confirms
            # the payment with Stripe and activates the boost.
            return_base = settings.BASE_URL.rstrip('/') + reverse('stripe-boost-return')
            success_url = return_base + "?session_id={CHECKOUT_SESSION_ID}"
            cancel_url = return_base + "?cancelled=1"
        else:
            frontend_base = getattr(settings, 'FRONTEND_URL', None) or os.getenv('FRONTEND_URL', 'http://localhost:3000')
            success_url = f"{frontend_base}/boost-success?session_id={{CHECKOUT_SESSION_ID}}"
            cancel_url = f"{frontend_base}/boost-cancelled"

        try:
            checkout_session = stripe.checkout.Session.create(
                mode='payment',
                payment_method_types=['card'],
                line_items=[
                    {
                        'price_data': {
                            'currency': 'usd',
                            'unit_amount': int(price * 100),
                            'product_data': {
                                'name': f'Poll Boost ({duration_days} days)',
                                'description': f'Boost for poll #{poll.id}',
                            },
                        },
                        'quantity': 1,
                    }
                ],
                metadata={
                    'type': 'poll_boost',
                    'poll_id': str(poll.id),
                    'user_id': str(request.user.id),
                    'duration_days': str(duration_days),
                },
                success_url=success_url,
                cancel_url=cancel_url,
            )
        except stripe.error.StripeError as e:
            return ApiResponse.error(
                message="Stripe payment failed",
                details=str(e),
                status_code=status.HTTP_400_BAD_REQUEST
            )

        return ApiResponse.success(
            data={
                'checkout_url': checkout_session.url,
                'session_id': checkout_session.id,
                'price': f"{price:.2f}",
                'duration_days': duration_days,
            },
            message="Stripe payment initiated",
            status_code=status.HTTP_200_OK
        )

    def get(self, request, poll_id=None):
        """Get boost details for a poll"""
        if poll_id:
            poll = get_object_or_404(Poll, id=poll_id)
            
            if hasattr(poll, 'boost') and poll.boost:
                serializer = PollBoostSerializer(poll.boost)
                return ApiResponse.success(
                    data=serializer.data,
                    message="Boost details retrieved",
                    status_code=status.HTTP_200_OK
                )
            else:
                return ApiResponse.error(
                    message="No boost found for this poll",
                    status_code=status.HTTP_404_NOT_FOUND
                )
        
        # Get all boosts by user
        user_boosts = PollBoost.objects.filter(user=request.user).order_by('-created_at')
        serializer = PollBoostSerializer(user_boosts, many=True)
        
        return ApiResponse.success(
            data=serializer.data,
            message="User boosts retrieved",
            status_code=status.HTTP_200_OK
        )


class CancelBoostView(APIView):
    """Cancel an active boost"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, poll_id):
        """Cancel boost for a poll"""
        poll = get_object_or_404(Poll, id=poll_id)
        
        # Check authorization
        if poll.user != request.user:
            return ApiResponse.error(
                message="You can only cancel boosts on your own polls",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        if not hasattr(poll, 'boost') or not poll.boost:
            return ApiResponse.error(
                message="No boost found for this poll",
                status_code=status.HTTP_404_NOT_FOUND
            )
        
        boost = poll.boost
        
        if not boost.is_active():
            return ApiResponse.error(
                message="Boost is not active",
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            boost.expire_boost()
            
            serializer = PollBoostSerializer(boost)
            
            return ApiResponse.success(
                data=serializer.data,
                message="Boost cancelled successfully",
                status_code=status.HTTP_200_OK
            )
        
        except Exception as e:
            return ApiResponse.error(
                message="Error canceling boost",
                details=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
