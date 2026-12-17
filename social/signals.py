from django.db.models.signals import post_save
from django.dispatch import receiver
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from .models import UserRelationship, Activity, Notification
from .utils import create_follow_notification, create_notification


@receiver(post_save, sender=UserRelationship)
def broadcast_follow_request(sender, instance, created, **kwargs):
    """
    Send notification when someone follows a user.
    Notification model's post_save signal handles WebSocket broadcast.
    """
    try:
        if not created:
            return  # Only on new follow requests
        
        if instance.type != 'follow':
            return

        # Pending follow requests are handled explicitly in the follow request view.
        # Avoid creating a second generic follow notification here.
        if instance.status == 'pending':
            return
        
        create_follow_notification(follower=instance.sender, following_user=instance.receiver)

    
    except Exception as e:
        print(f"Error handling follow request: {str(e)}")



@receiver(post_save, sender=UserRelationship)
def broadcast_block_notification(sender, instance, created, **kwargs):
    """
    Send notification when someone blocks/unblocks a user.
    Notification model's post_save signal handles WebSocket broadcast.
    """
    try:
        if instance.type != 'block':
            return
        
        if created:
            # User blocked
            title = f"{instance.sender.name or instance.sender.username} blocked you"
            body = "You won't see their posts or messages"
        else:
            # User unblocked
            title = f"{instance.sender.name or instance.sender.username} unblocked you"
            body = "You can now see their posts again"
        
        create_notification(
            user=instance.receiver,
            title=title,
            body=body,
            notification_type='block',
            send_push=True
        )
        # WebSocket broadcast handled by Notification post_save signal
    
    except Exception as e:
        print(f"Error handling block notification: {str(e)}")


@receiver(post_save, sender=Notification)
def broadcast_new_notification(sender, instance, created, **kwargs):
    """
    Broadcast new notifications to user via WebSocket in real-time.
    Also broadcasts updated notification count.
    Triggers whenever a new notification is created.
    """
    try:
        if not created:
            return  # Only broadcast on new notifications
        
        from .serializers import NotificationSerializer
        
        # Serialize the notification with all details
        serializer = NotificationSerializer(instance)
        notification_data = serializer.data
        
        # Broadcast to user's notification group
        channel_layer = get_channel_layer()
        if channel_layer:
            group_name = f"notifications_{instance.user.id}"
            event = {
                'type': 'new_notification',
                'data': notification_data
            }
            async_to_sync(channel_layer.group_send)(group_name, event)
            
            # Also broadcast updated notification count
            unread_count = Notification.objects.filter(
                user=instance.user,
                is_read=False,
                is_deleted=False
            ).count()
            
            count_group_name = f"counts_{instance.user.id}"
            count_event = {
                'type': 'notification_count_update',
                'count': unread_count,
                'total': Notification.objects.filter(
                    user=instance.user,
                    is_deleted=False
                ).count()
            }
            async_to_sync(channel_layer.group_send)(count_group_name, count_event)
    
    except Exception as e:
        print(f"Error broadcasting new notification: {str(e)}")
