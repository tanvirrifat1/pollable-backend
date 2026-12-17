from rest_framework import serializers
from .models import PollBoost


class PollBoostSerializer(serializers.ModelSerializer):
    poll_title = serializers.CharField(source='poll.title', read_only=True)
    user_name = serializers.CharField(source='user.email', read_only=True)
    is_active = serializers.SerializerMethodField()
    time_remaining = serializers.SerializerMethodField()
    
    class Meta:
        model = PollBoost
        fields = [
            'id', 'poll', 'poll_title', 'user', 'user_name',
            'boost_duration_days', 'boost_multiplier', 'status',
            'started_at', 'expires_at', 'is_active', 'time_remaining',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'user', 'user_name', 'poll_title',
            'started_at', 'created_at', 'updated_at'
        ]
    
    def get_is_active(self, obj):
        return obj.is_active()
    
    def get_time_remaining(self, obj):
        if obj.is_active():
            from django.utils import timezone
            remaining = (obj.expires_at - timezone.now()).total_seconds() / 3600
            return round(remaining, 2)  # Return hours
        return 0



from rest_framework import serializers
from .models import Subscription, SubscriptionPlan, Description


class PlanDescriptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Description
        fields = ['text']

class SubscriptionPlanSerializer(serializers.ModelSerializer):
    descriptions = PlanDescriptionSerializer(many=True, read_only=True)
    current_plan_info = serializers.SerializerMethodField()

    class Meta:
        model = SubscriptionPlan
        fields = ['id', 'name', 'price', 'monthly_price', 'current_plan_info', 'yearly_price', 'apple_product_id', 'google_product_id', 'descriptions']

    def get_current_plan_info(self, obj):
        request = self.context.get('request')
        if request and request.user and request.user.is_authenticated:
            subsc = Subscription.objects.filter(user=request.user, plan=obj, is_active=True).first()
            if subsc:
                return {
                    'id': subsc.id,
                    'status': subsc.status,
                    'is_active': subsc.is_active,
                    'plan_type:': 'monthly' if subsc.duration_days == 30 else 'yearly',
                    'start_date': subsc.start_date,
                    'end_date': subsc.end_date,
                    'auto_renew': subsc.auto_renew
                }
        return None



class SubscriptionSerializer(serializers.ModelSerializer):
    plan = SubscriptionPlanSerializer(read_only=True)
    plan_id = serializers.PrimaryKeyRelatedField(
        queryset=SubscriptionPlan.objects.all(), source='plan', write_only=True
    )

    class Meta:
        model = Subscription
        fields = [
            'id', 'user', 'plan', 'plan_id', 'status', 'price',
            'duration_days', 'start_date', 'end_date',
            'is_active', 'auto_renew', 'provider', 'stripe_subscription_id'
        ]
        read_only_fields = ['id', 'user', 'price', 'start_date', 'end_date']