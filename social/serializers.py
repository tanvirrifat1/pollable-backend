from rest_framework import serializers
from .models import UserRelationship, Activity, Notification, DeviceToken
from accounts.models import CustomUser
from django.conf import settings


class UserMinimalSerializer(serializers.ModelSerializer):
    full_image = serializers.SerializerMethodField()
    class Meta:
        model = CustomUser
        # No phone: these are other people (actors in notifications/activities).
        fields = ['id', 'username', 'name', 'image', 'full_image', 'is_premium']

    def get_full_image(self, obj):
        request = self.context.get('request')
        if obj.image:
            if request:
                return f"{settings.BASE_URL}{obj.image.url}"
            return f"{settings.BASE_URL}{obj.image.url}"
        return None


class UserRelationshipSerializer(serializers.ModelSerializer):
    sender_data = UserMinimalSerializer(source='sender', read_only=True)
    receiver_data = UserMinimalSerializer(source='receiver', read_only=True)

    class Meta:
        model = UserRelationship
        fields = ['id', 'sender', 'sender_data', 'receiver', 'receiver_data', 'type', 'status', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class ActivitySerializer(serializers.ModelSerializer):
    actor_data = UserMinimalSerializer(source='actor', read_only=True)
    receiver_data = UserMinimalSerializer(source='receiver', read_only=True)
    poll_info = serializers.SerializerMethodField()
    from_user = serializers.SerializerMethodField()

    class Meta:
        model = Activity
        fields = [
            'id', 'actor', 'actor_data', 'from_user', 'receiver', 'receiver_data',
            'poll', 'poll_info', 'message', 'chat_room', 'type', 'content',
            'is_deleted', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']

    def get_poll_info(self, obj):
        """Return poll information if activity is poll-related"""
        if obj.poll:
            return {
                'id': obj.poll.id,
                'title': obj.poll.title,
                'image': f"{settings.BASE_URL}{obj.poll.image.url}" if obj.poll.image else None,
                'created_at': obj.poll.created_at.isoformat()
            }
        return None

    def get_from_user(self, obj):
        """Return information about the user who performed the action"""
        if obj.actor:
            return {
                'id': obj.actor.id,
                'username': obj.actor.username,
                'is_premium': obj.actor.is_premium,
                'name': obj.actor.name,
                'image': obj.actor.image.url if obj.actor.image else None,
                'full_image': f"{settings.BASE_URL}{obj.actor.image.url}" if obj.actor.image else None
            }
        return None
    


class MyActivitySerializer(serializers.ModelSerializer):
    actor_data = UserMinimalSerializer(source='actor', read_only=True)
    receiver_data = UserMinimalSerializer(source='receiver', read_only=True)
    poll_info = serializers.SerializerMethodField()
    from_user = serializers.SerializerMethodField()
    content = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Activity
        fields = [
            'id', 'actor', 'actor_data', 'from_user', 'receiver', 'receiver_data',
            'poll', 'poll_info', 'message', 'chat_room', 'type', 'content',
            'is_deleted', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']

    def get_poll_info(self, obj):
        """Return poll information if activity is poll-related"""
        if obj.poll:
            return {
                'id': obj.poll.id,
                'title': obj.poll.title,
                'image': f"{settings.BASE_URL}{obj.poll.image.url}" if obj.poll.image else None,
                'created_at': obj.poll.created_at.isoformat()
            }
        return None

    def get_from_user(self, obj):
        """Return information about the user who performed the action"""
        if obj.actor:
            return {
                'id': obj.actor.id,
                'username': obj.actor.username,
                'name': obj.actor.name,
                'image': obj.actor.image.url if obj.actor.image else None,
                'full_image': f"{settings.BASE_URL}{obj.actor.image.url}" if obj.actor.image else None,
                'is_premium': obj.actor.is_premium
            }
        return None
    
    def get_content(self, obj):
        """my activities should have more descriptive content based on type"""
        if obj.type == 'poll_vote':
            return f"You voted on {obj.poll.title}"
        elif obj.type == 'poll_comment':
            return f"You commented on {obj.poll.title}"
        elif obj.type == 'poll_react':
            return f"You reacted to {obj.poll.title}"
        elif obj.type == 'poll_report':
            return f"You reported {obj.poll.title}"
        elif obj.type == 'message_request':
            return f"You sent a message request to {obj.receiver.username}"
        elif obj.type == 'message':
            return f"You sent a message to {obj.receiver.username}"
        elif obj.type == 'follow':
            return f"You followed {obj.receiver.username}"
        elif obj.type == 'mention':
            # The actor of a mention is the poll's creator who tagged the receiver.
            if obj.poll:
                return f"You tagged {obj.receiver.username} in {obj.poll.title}"
            return f"You mentioned {obj.receiver.username}"
        return obj.content or ""


class NotificationSerializer(serializers.ModelSerializer):
    activity_data = ActivitySerializer(source='activity', read_only=True)
    user_info = UserMinimalSerializer(source='user', read_only=True)
    poll_info = serializers.SerializerMethodField()
    from_user = serializers.SerializerMethodField()

    class Meta:
        model = Notification
        fields = [
            'id', 'user', 'activity', 'activity_data', 'user_info', 'notification_type',
            'title', 'body', 'poll_info', 'from_user', 'is_read', 'is_deleted', 'created_at'
        ]
        read_only_fields = ['id', 'user', 'user_info', 'created_at']

    def get_poll_info(self, obj):
        """Return poll information if notification is poll-related"""
        if obj.activity and obj.activity.poll:
            return {
                'id': obj.activity.poll.id,
                'title': obj.activity.poll.title,
                'image': obj.activity.poll.image.url if obj.activity.poll.image else None,
                'is_premium': obj.activity.poll.user.is_premium,
                'full_image': f"{settings.BASE_URL}{obj.activity.poll.image.url}" if obj.activity.poll.image else None,
                'created_at': obj.activity.poll.created_at.isoformat()
            }
        return None

    def get_from_user(self, obj):
        """Return information about the user who performed the action (actor)"""
        if obj.activity and obj.activity.actor:
            return {
                'id': obj.activity.actor.id,
                'username': obj.activity.actor.username,
                'is_premium': obj.activity.actor.is_premium,
                'name': obj.activity.actor.name,
                'image': obj.activity.actor.image.url if obj.activity.actor.image else None,
                'full_image': f"{settings.BASE_URL}{obj.activity.actor.image.url}" if obj.activity.actor.image else None,
                **self._follow_state(obj.activity.actor),
            }
        return None

    def _follow_state(self, actor):
        """Whether the notified user already follows the actor (for a Follow back button)."""
        user = self.context.get('user')
        if not user or not user.is_authenticated:
            return {}
        from social.models import UserRelationship
        rel = UserRelationship.objects.filter(sender=user, receiver=actor, type='follow').values_list('status', flat=True).first()
        return {'is_following': rel == 'active', 'follow_request_sent': rel == 'pending'}


class DeviceTokenSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeviceToken
        fields = ['id', 'token', 'device_type', 'device_name', 'is_active', 'created_at']
        read_only_fields = ['id', 'created_at']

    def validate_token(self, value):
        if not value or len(value) < 10:
            raise serializers.ValidationError("Invalid device token")
        return value
