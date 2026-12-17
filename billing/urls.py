from django.urls import path

from billing.views import checkout_stripe, confirm_stripe_checkout, stripe_return, stripe_boost_return
from billing.boost_views import BoostPlansView, BoostPollView, CancelBoostView
from billing.views import SubscriptionView

from billing.webhooks.boost_stripe_webhook import stripe_boost_webhook
from billing.webhooks.iap_webhook import iap_webhook
from billing.webhooks.stripe_webhook import stripe_webhook


urlpatterns = [
    # Poll boost endpoints
    path('boost/', BoostPollView.as_view(), name='boost-poll'),
    path('boost/plans/', BoostPlansView.as_view(), name='boost-plans'),
    path('stripe/boost-return/', stripe_boost_return, name='stripe-boost-return'),
    path('boost/<int:poll_id>/', BoostPollView.as_view(), name='boost-poll-detail'),
    path('boost/<int:poll_id>/cancel/', CancelBoostView.as_view(), name='cancel-boost'),

    path('stripe/checkout/', checkout_stripe, name='stripe-checkout'),
    path('stripe/confirm/', confirm_stripe_checkout, name='stripe-confirm'),
    path('stripe/return/', stripe_return, name='stripe-return'),
    path('subscription/', SubscriptionView.as_view(), name='subscription'),

    path('webhook/stripe/', stripe_webhook, name='stripe-webhook'),
    path('webhook/stripe/boost/', stripe_boost_webhook, name='stripe-boost-webhook'),
    path('webhook/iap/', iap_webhook, name='iap-webhook'),
]

