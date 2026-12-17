"""
Signal handlers for real-time poll updates.
Broadcasts poll interactions (votes, reactions, comments) to all connected users viewing the feed.
Client filters by poll_id to only update relevant polls.
"""

from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from django.utils import timezone

from social.utils import create_notification

from .models import Poll, PollInteraction, PollTagPeople
from social.models import Activity, Notification
from .serializers import PollSerializer, PollTagPeopleSerializer


@receiver(post_save, sender=PollInteraction)
def broadcast_poll_interaction(sender, instance, created, **kwargs):
    """
    Broadcast poll interactions (vote, react, comment) to all users on polls_updates channel.
    Users only process updates for polls visible in their feed (client-side filtering by poll_id).
    """
    try:
        channel_layer = get_channel_layer()
        if not channel_layer:
            return
        
        poll = instance.poll
        group_name = "polls_updates"
        
        # Serialize the updated poll, passing the user context
        poll_serializer = PollSerializer(poll, context={'user': instance.user})
        poll_data = poll_serializer.data
        
        interaction_type = instance.type
        
        event = {
            'type': 'poll_interaction',
            'poll_id': poll.id,
            'interaction_type': interaction_type,
            'actor': {
                'user_id': instance.user.id,
                'username': instance.user.username,
            } if instance.user else None,
            'content': instance.content if instance.content else None,
            'data': {
                'poll': poll_data,
                'interaction': {
                    'id': instance.id,
                    'type': instance.type,
                    'content': instance.content,
                    'created_at': instance.created_at.isoformat(),
                    'user_id': instance.user.id if instance.user else None,
                    'is_anonymous': getattr(instance, 'is_anonymous', False),
                },
                'timestamp': timezone.now().isoformat()
            }
        }
        
        # Broadcast to all connected users
        async_to_sync(channel_layer.group_send)(group_name, event)
        
    except Exception as e:
        print(f"Error broadcasting poll interaction: {str(e)}")


@receiver(post_save, sender=Poll)
def broadcast_poll_update(sender, instance, created, **kwargs):
    """
    Broadcast poll updates (title, description, close, etc) to all users.
    Only broadcast if poll is being updated, not when newly created.
    """
    try:
        if created:
            return  # Don't broadcast on creation
        
        channel_layer = get_channel_layer()
        if not channel_layer:
            return
        
        poll = instance
        group_name = "polls_updates"
        
        # Serialize the updated poll
        poll_serializer = PollSerializer(poll, context={'user': poll.user})
        poll_data = poll_serializer.data
        
        event = {
            'type': 'poll_updated',
            'poll_id': poll.id,
            'data': {
                'poll': poll_data,
                'timestamp': timezone.now().isoformat()
            }
        }
        
        # Broadcast to all connected users
        async_to_sync(channel_layer.group_send)(group_name, event)
        
    except Exception as e:
        print(f"Error broadcasting poll update: {str(e)}")


@receiver(post_delete, sender=PollInteraction)
def broadcast_interaction_deleted(sender, instance, **kwargs):
    """
    Broadcast when an interaction is deleted (e.g., reaction removed, bookmark deleted).
    """
    try:
        channel_layer = get_channel_layer()
        if not channel_layer:
            return
        
        poll = instance.poll
        group_name = "polls_updates"
        
        # Serialize the updated poll
        poll_serializer = PollSerializer(poll, context={'user': poll.user})
        poll_data = poll_serializer.data
        
        event = {
            'type': 'poll_interaction',
            'poll_id': poll.id,
            'interaction_type': f"{instance.type}_removed",
            'data': {
                'poll': poll_data,
                'removed_interaction': {
                    'id': instance.id,
                    'type': instance.type,
                },
                'timestamp': timezone.now().isoformat()
            }
        }
        
        # Broadcast to all connected users
        async_to_sync(channel_layer.group_send)(group_name, event)
        
    except Exception as e:
        print(f"Error broadcasting interaction delete: {str(e)}")




@receiver(post_save, sender=PollTagPeople)
def notify_tagged_user(sender, instance, created, **kwargs):
    """
    Send notification to user when they are tagged in a poll.
    """
    if created:
        poll = instance.poll
        tagged = instance.user
        actor = poll.user
        if tagged != actor:
            activity = Activity.objects.create(
                actor=actor,
                receiver=tagged,
                poll=poll,
                type='mention',
                content=f"You were tagged in a poll: {poll.title}"
            )
            create_notification(
                user=tagged,
                activity=activity,
                title=f"{actor.username} tagged you in a poll",
                body=poll.title,
                notification_type='mention',
                send_push=True
            )

