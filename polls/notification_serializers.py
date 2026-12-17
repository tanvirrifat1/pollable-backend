from rest_framework import serializers
from .notifications import Notification


class NotificationSerializer(serializers.ModelSerializer):
    actor_name = serializers.CharField(source='actor.email', read_only=True)
    poll_title = serializers.CharField(source='poll.title', read_only=True)
    
    class Meta:
        model = Notification
        fields = [
            'id', 'notification_type', 'actor', 'actor_name',
            'poll', 'poll_title', 'message', 'is_read', 'read_at',
            'metadata', 'created_at'
        ]
        read_only_fields = [
            'id', 'actor_name', 'poll_title', 'read_at', 'created_at'
        ]
