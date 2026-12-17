


from django.db.models.signals import post_save
from django.dispatch import receiver
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from chats.models import MessageRequest, Message, ChatRoom
from social.models import Activity
from social.utils import create_notification, create_message_request_notification


@receiver(post_save, sender=MessageRequest)
def broadcast_message_request(sender, instance, created, **kwargs):
    """
    Broadcast new message requests to the receiver in real-time.
    Also create and send notification.
    """
    print(f"MessageRequest signal triggered for instance {instance.id}, created: {created}")
    try:
        if not created:
            return  # Only broadcast on creation
        
        channel_layer = get_channel_layer()
        if not channel_layer:
            return
        
        group_name = f"message_requests_{instance.receiver.id}"
        
        event = {
            'type': 'new_message_request',
            'message_request_id': instance.id,
            'sender_id': instance.sender.id,
            'sender_username': instance.sender.username if instance.sender else None,
            'sender_image': instance.sender.image.url if instance.sender and instance.sender.image else None,
            'created_at': instance.created_at.isoformat(),
        }
        
        # Broadcast to the receiver's group
        async_to_sync(channel_layer.group_send)(group_name, event)
        
        # The only place this notification is made, for every way a request
        # is created; it carries an Activity so the app gets from_user/room.
        create_message_request_notification(
            instance.sender, instance.receiver, chat_room=instance.chat_room
        )
        
    except Exception as e:
        print(f"Error broadcasting message request: {str(e)}")


@receiver(post_save, sender=MessageRequest)
def broadcast_message_request_update(sender, instance, created, **kwargs):
    """
    Broadcast updates to message requests (accepted/rejected) to the sender in real-time.
    Also create and send notification for accept.
    """
    try:
        if created:
            return  # Only broadcast on updates
        
        channel_layer = get_channel_layer()
        if not channel_layer:
            return
        
        group_name = f"message_requests_{instance.receiver.id}"
        
        event = {
            'type': 'message_request_update',
            'message_request_id': instance.id,
            'receiver_id': instance.receiver.id,
            'receiver_username': instance.receiver.username if instance.receiver else None,
            'receiver_image': instance.receiver.image.url if instance.receiver and instance.receiver.image else None,
            'status': instance.status,
            'updated_at': instance.created_at.isoformat(),
        }
        
        # Broadcast to the sender's group
        async_to_sync(channel_layer.group_send)(group_name, event)

        # An accepted request moves the room into the receiver's inbox.
        for user_id in (instance.sender_id, instance.receiver_id):
            async_to_sync(channel_layer.group_send)(f"user_chats_{user_id}", {"type": "chat_list_refresh"})
        
        # Send notification to sender if accepted
        if instance.status == 'accepted':
            title = f"{instance.receiver.name or instance.receiver.username} accepted your message request"
            body = "You can now message them"

            activity = Activity.objects.create(
                actor=instance.receiver,
                receiver=instance.sender,
                type='message_request',
                chat_room=instance.chat_room,
                content="Accepted your message request",
            )
            create_notification(
                user=instance.sender,
                activity=activity,
                title=title,
                body=body,
                notification_type='message_request_accepted',
                send_push=True
            )
        
    except Exception as e:
        print(f"Error broadcasting message request update: {str(e)}")


@receiver(post_save, sender=Message)
def broadcast_message_count_update(sender, instance, created, **kwargs):
    """
    Broadcast updated message counts to all chat room members when a new message is created.
    This allows clients to update their unread message badges efficiently.
    """
    try:
        if not created:
            return  # Only on new messages
        
        channel_layer = get_channel_layer()
        if not channel_layer:
            return
        
        # Get all members of the chat room except the sender
        chat_room = instance.chat_room
        members = chat_room.members.all().exclude(user=instance.sender)
        
        # Broadcast message count update to each member
        for member in members:
            # Count unread messages for this member in this chat room
            unread_in_room = Message.objects.filter(
                chat_room=chat_room,
                is_deleted=False,
                is_read=False
            ).exclude(sender=member.user).count()
            
            # Get all unread messages for this member across all chat rooms
            all_unread = Message.objects.filter(
                chat_room__members__user=member.user,
                is_deleted=False,
                is_read=False
            ).exclude(sender=member.user).count()
            
            count_group_name = f"counts_{member.user.id}"
            count_event = {
                'type': 'message_count_update',
                'count': all_unread,
                'chat_room_id': chat_room.id,
                'room_unread_count': unread_in_room
            }
            async_to_sync(channel_layer.group_send)(count_group_name, count_event)
    
    except Exception as e:
        print(f"Error broadcasting message count: {str(e)}")



def _room_read_count(chat_room):
    """Same shape as ChatConsumer.get_room_read_count, for list updates."""
    unread = Message.objects.filter(chat_room=chat_room, is_deleted=False, is_read=False)
    return {
        "total_messages": chat_room.messages.filter(is_deleted=False).count(),
        "read_status": [
            {
                "user_id": m.user_id,
                "username": m.user.username,
                "unread_count": unread.exclude(sender_id=m.user_id).count(),
            }
            for m in chat_room.members.select_related('user')
        ],
    }


@receiver(post_save, sender=Message)
def broadcast_message_to_chat_lists(sender, instance, created, **kwargs):
    """
    Push every new message to the chat list socket (ws/chats/) of each room
    member, so open lists update their preview, order and unread badge live.
    """
    if not created:
        return
    try:
        from chats.serializers import MessageSerializer

        channel_layer = get_channel_layer()
        if not channel_layer:
            return

        chat_room = instance.chat_room
        read_count = _room_read_count(chat_room)
        for member in chat_room.members.select_related('user'):
            data = MessageSerializer(instance, context={'user': member.user}).data
            async_to_sync(channel_layer.group_send)(
                f"user_chats_{member.user_id}",
                {"type": "chat_list_message", "message": data, "read_count": read_count},
            )
    except Exception as e:
        print(f"Error broadcasting message to chat lists: {str(e)}")


# @receiver(post_save, sender=Message)
# def broadcast_new_message(sender, instance, created, **kwargs):
#     """
#     Send notification to all chat room members when a new message is sent.
#     """
#     try:
#         if not created:
#             return  # Only on new messages
        
#         # Get all members except the sender
#         chat_room = instance.chat_room
#         members = chat_room.members.exclude(user=instance.sender)
        
#         for member in members:
#             title = f"{instance.sender.name or instance.sender.username}"
#             body = instance.content if instance.message_type == 'text' else "Sent an image"
            
#             create_notification(
#                 user=member.user,
#                 title=title,
#                 body=body,
#                 notification_type='new_message',
#                 send_push=True
#             )
    
#     except Exception as e:
#         print(f"Error broadcasting new message: {str(e)}")