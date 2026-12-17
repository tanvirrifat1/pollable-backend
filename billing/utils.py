from datetime import timedelta
from django.utils import timezone
from .models import Subscription


def check_user_subscription(user):
    """
    Check if the user has an active subscription.
    Returns True if active subscription exists, else False.
    """
    subscription_obj = Subscription.objects.filter(user=user, is_active=True, end_date__gt=timezone.now()).first()
    if subscription_obj:
        return {"is_subscribed": True, "subscription": subscription_obj}
    return {"is_subscribed": False, "subscription": None}









from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings
from datetime import datetime


def send_invoice_email(user, invoice, subscription, subscription_plan):

    try:
        context = {
            "site_name": "Pollable",
            "user_name": user.name,
            "invoice_number": invoice.number or "N/A",
            "plan_name": subscription_plan.name,
            "amount": (invoice.amount_paid or 0) / 100,
            "currency": (invoice.currency or "USD").upper(),
            "start_date": subscription.start_date.date(),
            "end_date": subscription.end_date.date(),
            "year": datetime.now().year,
            "date": datetime.now().date(),
        }

        subject = f"Your {context['site_name']} Invoice #{context['invoice_number']}"

        html_content = render_to_string(
            "emails/invoice_email.html",
            context
        )

        email = EmailMultiAlternatives(
            subject,
            "",
            settings.DEFAULT_FROM_EMAIL,
            [user.email],
        )

        email.attach_alternative(html_content, "text/html")
        email.send()
    except Exception:
        pass




from django.apps import apps
from django.core.exceptions import ImproperlyConfigured

def save_payment_history(**kwargs):
    """
    Save payment history using provided kwargs.
    Unknown kwargs are ignored.
    """
    PaymentHistory = apps.get_model("billing", "PaymentHistory")
    if PaymentHistory is None:
        raise ImproperlyConfigured("billing.PaymentHistory model is not available")

    model_fields = {f.name for f in PaymentHistory._meta.concrete_fields}
    payload = {k: v for k, v in kwargs.items() if k in model_fields}

    if not payload:
        raise ValueError("No valid fields provided for PaymentHistory")

    return PaymentHistory.objects.create(**payload)


class SubscriptionUtils:
    @staticmethod
    def has_active_subscription(user):
        """Check if the user has an active premium subscription.
            returns True if active subscription exists, else False.
        """
        return Subscription.objects.filter(user=user, status='active', end_date__gt=timezone.now()).exists()
    
    @staticmethod
    def get_active_subscription(user):
        """Get the active subscription for the user, if any.
            returns the subscription object if active subscription exists, else None.
        """
        return Subscription.objects.filter(user=user, status='active', end_date__gt=timezone.now()).first() 