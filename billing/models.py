from django.db import models
from django.conf import settings
from django.core.cache import cache

# Subscription Plan Model
class SubscriptionPlan(models.Model):
    name = models.CharField(max_length=50, unique=True)  # Name of the plan (e.g., "Free", "Premium")
    price = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)  # Deprecated: use monthly_price or yearly_price
    monthly_price = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)  # Monthly subscription price
    yearly_price = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)  # Yearly subscription price
    
    # Apple / Google product IDs
    apple_product_id = models.CharField(max_length=255, blank=True, null=True)
    google_product_id = models.CharField(max_length=255, blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        pricing = f"Monthly: ${self.monthly_price}" if self.monthly_price else ""
        if self.yearly_price:
            pricing += f" / Yearly: ${self.yearly_price}" if pricing else f"Yearly: ${self.yearly_price}"
        return f"{self.name} - {pricing if pricing else 'Free'}"

# Description Model
class Description(models.Model):
    plan = models.ForeignKey(SubscriptionPlan, on_delete=models.CASCADE, related_name="descriptions", null=True, blank=True)  # ForeignKey to SubscriptionPlan
    text = models.CharField(max_length=500,)  # The actual description text
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.text[:50]  # Return a preview of the description text


# Subscription Model
class Subscription(models.Model):
    """
    """
    STATUS_CHOICES = [
        ('free', 'Free'),
        ('premium', 'Premium'),
        ('canceled', 'Canceled'),
        ("expired", "Expired"),
        ("refunded", "Refunded"),
        ("paused", "Paused"),
        ("trial", "Trial"),
        ("incomplete", "Incomplete")
    ]
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='subscription')
    plan = models.ForeignKey(SubscriptionPlan, on_delete=models.CASCADE, related_name='subscription', blank=True, null=True)  # Link to SubscriptionPlan model
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='free')  # Free or Premium status
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    duration_days = models.PositiveIntegerField(default=30)  # default 1 month 
    start_date = models.DateTimeField(auto_now_add=True)
    end_date = models.DateTimeField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    auto_renew = models.BooleanField(default=False)

     # Payment provider
    PROVIDER_CHOICES = [
        ("stripe", "Stripe"),
        ("apple", "Apple"),
        ("google", "Google"),
    ]
    provider = models.CharField(max_length=10, choices=PROVIDER_CHOICES, default="stripe", db_index=True)
    environment = models.CharField(max_length=50, blank=True, null=True)

    # Stripe
    stripe_subscription_id = models.CharField(max_length=255, blank=True, null=True, db_index=True)
    payment_intent_id = models.CharField(max_length=255, blank=True, null=True, db_index=True)

    # Apple
    apple_original_transaction_id = models.CharField(max_length=255, blank=True, null=True, db_index=True)
    apple_receipt = models.TextField(blank=True, null=True)

    # Google
    google_purchase_token = models.CharField(max_length=255, blank=True, null=True, db_index=True)
    google_order_id = models.CharField(max_length=255, blank=True, null=True)

    invoice = models.FileField(upload_to='invoices/', blank=True, null=True, )
    reminder_sent = models.JSONField(default=list, blank=True)  # To track sent reminders
    last_event_id = models.CharField(max_length=100, null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


    def __str__(self):
        return f"{self.user.email} -  ({self.status.capitalize()})"
    
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        cache.delete('admin_management_total_users_list')
        # Always update is_premium flag on user after saving subscription
        self.user.is_premium = True if (self.status == 'premium' and self.is_active) else False
        self.user.save(update_fields=['is_premium'])



class Refund(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='refunds')
    subscription = models.ForeignKey(Subscription, on_delete=models.CASCADE, related_name='refunds')
    stripe_refund_id = models.CharField(max_length=255, blank=True, null=True, db_index=True)  # Stripe refund ID - indexed for performance
    payment_intent_id = models.CharField(max_length=255, blank=True, null=True, db_index=True)  # Stripe payment intent ID - indexed for performance
    reason = models.TextField(blank=True, null=True)
    rejected_reason = models.TextField(blank=True, null=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    status = models.CharField(max_length=20, choices=[('requested', 'Requested'), ('refunded', 'Refunded'), ('rejected', 'Rejected')], default='requested')
    requested_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(blank=True, null=True)
    rejected_at = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        return f"Refund for {self.subscription.user.email} - Amount: {self.amount}"
    
class SubscriptionHistory(models.Model):
    STATUS_CHOICES = [
        ('free', 'Free'),
        ('premium', 'Premium'),
    ]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='subscription_history')
    plan = models.ForeignKey(SubscriptionPlan, on_delete=models.CASCADE, related_name='subscription_history', blank=True, null=True)  # Link to SubscriptionPlan model
    stripe_subscription_id = models.CharField(max_length=255, blank=True, null=True)  # Stripe subscription ID
    payment_intent_id = models.CharField(max_length=255, blank=True, null=True)  # Stripe payment intent ID
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='free')  # Free or Premium status
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    duration_days = models.PositiveIntegerField(default=30)  # default 1 month  
    start_date = models.DateTimeField(auto_now_add=True)
    end_date = models.DateTimeField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    auto_renew = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.email} - {self.status.capitalize()} ({self.start_date.date()} to {self.end_date.date() if self.end_date else 'N/A'})"
    

    

# Poll Boost Model
class PollBoost(models.Model):
    from django.utils import timezone
    from datetime import timedelta
    from polls.models import Poll
    
    poll = models.OneToOneField(Poll, on_delete=models.CASCADE, related_name='boost')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='boosted_polls')
    
    boost_duration_days = models.PositiveIntegerField(default=7)
    boost_multiplier = models.FloatField(default=2.0)  # Visibility multiplier
    
    status = models.CharField(
        max_length=20,
        choices=[('active', 'Active'), ('expired', 'Expired'), ('canceled', 'Canceled')],
        default='active',
        db_index=True
    )
    
    started_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    # Checkout session that paid for the current boost (makes activation idempotent)
    stripe_session_id = models.CharField(max_length=255, blank=True, null=True, db_index=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def save(self, *args, **kwargs):
        if not self.expires_at:
            from django.utils import timezone
            from datetime import timedelta
            self.expires_at = timezone.now() + timedelta(days=self.boost_duration_days)
        super().save(*args, **kwargs)
    
    def is_active(self):
        from django.utils import timezone
        return self.status == 'active' and timezone.now() < self.expires_at
    
    def expire_boost(self):
        self.status = 'expired'
        self.save()
    
    def __str__(self):
        return f"Boost for Poll {self.poll.id} by {self.user.email}"
    
    class Meta:
        db_table = 'billing_pollboost'
        ordering = ['-created_at']


