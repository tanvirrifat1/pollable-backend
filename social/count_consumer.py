import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser
from rest_framework_simplejwt.tokens import AccessToken
from urllib.parse import unquote
from .models import Notification
from chats.models import Message, ChatRoom, ChatRoomMember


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


class CountConsumer(AsyncWebsocketConsumer):
    """
    Real-time consumer for notification and message counts
    URL: ws/counts/?token=JWT_TOKEN
    
    Broadcasts:
        - notification_count: {unread_count: int}
        - message_count: {unread_count: int}
        - unread_chat_rooms: [{room_id: int, unread_count: int}]
    
    Actions:
        - get_counts: Get all counts immediately
    """
    
    async def connect(self):
        """Handle WebSocket connection"""
        self.user = self.scope.get("user")
        
        # Try JWT token if scope user not available
        if not self.user or not self.user.is_authenticated:
            self.user = await get_user_from_token(self.scope)
        
        if not self.user.is_authenticated:
            await self.close(code=4003)  # Unauthorized
            return

        self.count_group_name = f"counts_{self.user.id}"

        # Add to count group
        await self.channel_layer.group_add(
            self.count_group_name,
            self.channel_name
        )

        await self.accept()
        
        # Send initial counts on connect
        counts = await self.get_all_counts()
        await self.send(json.dumps({
            "type": "connection_established",
            "message": "Connected to counts",
            "counts": counts
        }))

    async def disconnect(self, close_code):
        """Handle WebSocket disconnection"""
        if hasattr(self, 'count_group_name'):
            await self.channel_layer.group_discard(
                self.count_group_name,
                self.channel_name
            )

    async def receive(self, text_data):
        """Handle incoming WebSocket messages"""
        try:
            data = json.loads(text_data)
            action = data.get('action')

            if action == 'get_counts':
                counts = await self.get_all_counts()
                await self.send(json.dumps({
                    "type": "counts_update",
                    "counts": counts
                }))
            else:
                await self.send_error("Unknown action")
        except json.JSONDecodeError:
            await self.send_error("Invalid JSON")
        except Exception as e:
            await self.send_error(str(e))

    async def notification_count_update(self, event):
        """Broadcast notification count update"""
        await self.send(json.dumps({
            "type": "notification_count",
            "unread_count": event['count'],
            "total_count": event.get('total', 0)
        }))

    async def message_count_update(self, event):
        """Broadcast message count update"""
        await self.send(json.dumps({
            "type": "message_count",
            "unread_count": event['count'],
            "chat_room_id": event.get('chat_room_id')
        }))

    async def unread_chats_update(self, event):
        """Broadcast unread chats update"""
        await self.send(json.dumps({
            "type": "unread_chats",
            "unread_rooms": event['rooms']
        }))

    @database_sync_to_async
    def get_all_counts(self):
        """Get all notification and message counts efficiently"""
        # Unread notifications count
        unread_notifications = Notification.objects.filter(
            user=self.user,
            is_read=False,
            is_deleted=False
        ).count()
        
        # Total notifications count
        total_notifications = Notification.objects.filter(
            user=self.user,
            is_deleted=False
        ).count()
        
        # Unread messages count and unread chat rooms
        user_chat_rooms = ChatRoom.objects.filter(
            members__user=self.user
        ).distinct()
        
        unread_messages = Message.objects.filter(
            chat_room__in=user_chat_rooms,
            is_deleted=False,
            is_read=False
        ).exclude(sender=self.user).count()
        
        # Get unread count per chat room
        unread_chats = []
        for room in user_chat_rooms:
            unread_count = Message.objects.filter(
                chat_room=room,
                is_deleted=False,
                is_read=False
            ).exclude(sender=self.user).count()
            
            if unread_count > 0:
                unread_chats.append({
                    "room_id": room.id,
                    "unread_count": unread_count
                })
        
        return {
            "notifications": {
                "unread": unread_notifications,
                "total": total_notifications
            },
            "messages": {
                "unread": unread_messages,
                "unread_chats": unread_chats
            }
        }

    @database_sync_to_async
    def get_notification_count(self):
        """Get unread notification count only"""
        return Notification.objects.filter(
            user=self.user,
            is_read=False,
            is_deleted=False
        ).count()

    @database_sync_to_async
    def get_message_counts(self):
        """Get message count by chat room"""
        user_chat_rooms = ChatRoom.objects.filter(
            members__user=self.user
        ).distinct()
        
        unread_chats = []
        total_unread = 0
        
        for room in user_chat_rooms:
            unread_count = Message.objects.filter(
                chat_room=room,
                is_deleted=False,
                is_read=False
            ).exclude(sender=self.user).count()
            
            if unread_count > 0:
                unread_chats.append({
                    "room_id": room.id,
                    "unread_count": unread_count
                })
                total_unread += unread_count
        
        return {
            "total": total_unread,
            "rooms": unread_chats
        }

    async def send_error(self, message):
        """Send error message"""
        await self.send(json.dumps({
            "type": "error",
            "message": message
        }))
