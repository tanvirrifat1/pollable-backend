import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser
from rest_framework_simplejwt.tokens import AccessToken
from urllib.parse import unquote
from .models import Notification, DeviceToken
from .serializers import NotificationSerializer
from chats.models import Message, ChatRoom


async def get_user_from_token(scope):
    """Extract and validate JWT token from WebSocket scope"""
    try:
        query_string = scope.get('query_string', b'').decode()
        token = None
        
        # Extract token from query string
        for param in query_string.split('&'):
            if param.startswith('token='):
                token = param.split('=', 1)[1]
                token = unquote(token)
                break
        
        if not token:
            return AnonymousUser()
        
        try:
            access_token = AccessToken(token)
            user_id = access_token['user_id']
            
            from accounts.models import CustomUser
            @database_sync_to_async
            def get_user():
                return CustomUser.objects.get(id=user_id)
            
            user = await get_user()
            return user
        except Exception:
            return AnonymousUser()
    except Exception:
        return AnonymousUser()


class NotificationConsumer(AsyncWebsocketConsumer):
    """
    Real-time notification consumer for web
    Url: ws/notifications/?token=JWT_TOKEN
    Expected WebSocket message format:
        {
            "action": "get_unread" | "mark_as_read" | "mark_all_as_read" | "delete_notification" | "get_latest",
            "notification_id": "optional for mark_as_read and delete_notification",
            "limit": "optional for get_latest, default 10"
        }
    Broadcasts:
        - new_notification: Sent when a new notification is created
        - notification_marked_read: Sent when a notification is marked as read
        - notification_deleted: Sent when a notification is deleted
    """
    async def connect(self):
        """Handle WebSocket connection"""
        self.user = self.scope.get("user")
        
        # Try JWT token if scope user not available
        if not self.user or not self.user.is_authenticated:
            self.user = await get_user_from_token(self.scope)
        
        if not self.user.is_authenticated:
            await self.close(code=4003)  # 4003 = Unauthorized
            return

        self.room_group_name = f"notifications_{self.user.id}"

        # Add to notifications group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )

        await self.accept()
        await self.send(json.dumps({
            "type": "connection_established",
            "message": "Connected to notifications"
        }))

        # Send unread notifications and count on connect
        unread = await self.get_unread_notifications()
        unread_count = await self.get_unread_count()
        total_count = await self.get_total_count()
        unread_messages = await self.get_unread_messages_count()
        
        await self.send(json.dumps({
            "type": "unread_notifications",
            "data": unread,
            "notification_count": {
                "unread": unread_count,
                "total": total_count
            },
            "message_count": {
                "unread": unread_messages
            }
        }))

    async def disconnect(self, close_code):
        """Handle WebSocket disconnection"""
        if hasattr(self, 'room_group_name'):
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )

    async def receive(self, text_data):
        """Handle incoming WebSocket messages"""
        try:
            data = json.loads(text_data)
            action = data.get('action')

            if action == 'get_unread':
                unread = await self.get_unread_notifications()
                unread_count = await self.get_unread_count()
                total_count = await self.get_total_count()
                unread_messages = await self.get_unread_messages_count()
                await self.send(json.dumps({
                    "type": "unread_notifications",
                    "data": unread,
                    "notification_count": {
                        "unread": unread_count,
                        "total": total_count
                    },
                    "message_count": {
                        "unread": unread_messages
                    }
                }))

            # mark_as_read, mark_all_as_read, get_latest, delete_notification
            elif action == 'mark_as_read':
                await self.handle_mark_as_read(data)
            elif action == 'mark_all_as_read':
                await self.handle_mark_all_as_read()
            elif action == 'delete_notification':
                await self.handle_delete_notification(data)
            elif action == 'get_latest':
                latest = await self.get_latest_notifications(data.get('limit', 10))
                unread_count = await self.get_unread_count()
                total_count = await self.get_total_count()
                unread_messages = await self.get_unread_messages_count()
                await self.send(json.dumps({
                    "type": "latest_notifications",
                    "data": latest,
                    "notification_count": {
                        "unread": unread_count,
                        "total": total_count
                    },
                    "message_count": {
                        "unread": unread_messages
                    }
                }))
            else:
                await self.send_error("Unknown action")
        except json.JSONDecodeError:
            await self.send_error("Invalid JSON")
        except Exception as e:
            await self.send_error(str(e))

    async def new_notification(self, event):
        """Broadcast new notification to user with count"""
        unread_count = await self.get_unread_count()
        total_count = await self.get_total_count()
        unread_messages = await self.get_unread_messages_count()
        
        await self.send(json.dumps({
            "type": "new_notification",
            "data": event['data'],
            "notification_count": {
                "unread": unread_count,
                "total": total_count
            },
            "message_count": {
                "unread": unread_messages
            }
        }))

    async def notification_marked_read(self, event):
        """Broadcast notification read status update with count"""
        unread_count = await self.get_unread_count()
        total_count = await self.get_total_count()
        unread_messages = await self.get_unread_messages_count()
        
        await self.send(json.dumps({
            "type": "notification_marked_read",
            "notification_id": event['notification_id'],
            "notification_count": {
                "unread": unread_count,
                "total": total_count
            },
            "message_count": {
                "unread": unread_messages
            }
        }))

    async def notification_deleted(self, event):
        """Broadcast notification deletion with count"""
        unread_count = await self.get_unread_count()
        total_count = await self.get_total_count()
        unread_messages = await self.get_unread_messages_count()
        
        await self.send(json.dumps({
            "type": "notification_deleted",
            "notification_id": event['notification_id'],
            "notification_count": {
                "unread": unread_count,
                "total": total_count
            },
            "message_count": {
                "unread": unread_messages
            }
        }))

    async def handle_mark_as_read(self, data):
        """Mark notification as read"""
        notification_id = data.get('notification_id')
        success = await self.mark_notification_as_read(notification_id)

        if success:
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "notification_marked_read",
                    "notification_id": notification_id
                }
            )

    async def handle_mark_all_as_read(self):
        """Mark all notifications as read"""
        count = await self.mark_all_notifications_as_read()
        unread_count = await self.get_unread_count()
        total_count = await self.get_total_count()
        unread_messages = await self.get_unread_messages_count()

        await self.send(json.dumps({
            "type": "all_marked_read",
            "marked_count": count,
            "notification_count": {
                "unread": unread_count,
                "total": total_count
            },
            "message_count": {
                "unread": unread_messages
            }
        }))

    async def handle_delete_notification(self, data):
        """Delete a notification"""
        notification_id = data.get('notification_id')
        success = await self.delete_notification(notification_id)

        if success:
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "notification_deleted",
                    "notification_id": notification_id
                }
            )

    @database_sync_to_async
    def get_unread_notifications(self):
        """Get all unread notifications"""
        notifications = Notification.objects.filter(
            user=self.user,
            is_read=False,
            is_deleted=False
        ).select_related('activity').order_by('-created_at')[:10]

        serializer = NotificationSerializer(notifications, many=True)
        return serializer.data

    @database_sync_to_async
    def get_latest_notifications(self, limit=10):
        """Get latest notifications"""
        notifications = Notification.objects.filter(
            user=self.user,
            is_deleted=False
        ).select_related('activity').order_by('-created_at')[:limit]

        serializer = NotificationSerializer(notifications, many=True)
        return serializer.data

    @database_sync_to_async
    def mark_notification_as_read(self, notification_id):
        """Mark notification as read"""
        try:
            notification = Notification.objects.get(id=notification_id, user=self.user)
            notification.is_read = True
            notification.save()
            return True
        except Notification.DoesNotExist:
            return False

    @database_sync_to_async
    def mark_all_notifications_as_read(self):
        """Mark all notifications as read"""
        count = Notification.objects.filter(
            user=self.user,
            is_read=False,
            is_deleted=False
        ).update(is_read=True)
        return count

    @database_sync_to_async
    def delete_notification(self, notification_id):
        """Soft delete a notification"""
        try:
            notification = Notification.objects.get(id=notification_id, user=self.user)
            notification.is_deleted = True
            notification.save()
            return True
        except Notification.DoesNotExist:
            return False

    async def send_error(self, message):
        """Send error message"""
        await self.send(json.dumps({
            "type": "error",
            "message": message
        }))

    @database_sync_to_async
    def get_unread_count(self):
        """Get unread notification count"""
        return Notification.objects.filter(
            user=self.user,
            is_read=False,
            is_deleted=False
        ).count()

    @database_sync_to_async
    def get_total_count(self):
        """Get total notification count"""
        return Notification.objects.filter(
            user=self.user,
            is_deleted=False
        ).count()

    @database_sync_to_async
    def get_unread_messages_count(self):
        """Get unread message count across all chat rooms"""
        user_chat_rooms = ChatRoom.objects.filter(
            members__user=self.user
        ).distinct()
        
        unread_count = Message.objects.filter(
            chat_room__in=user_chat_rooms,
            is_deleted=False,
            is_read=False
        ).exclude(sender=self.user).count()
        
        return unread_count
