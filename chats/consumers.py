import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.db.models import Q

from polls.utils import base64_to_image
from .models import ChatRoom, ChatRoomMember, Message, MessageRequest, UserBlock
from .serializers import MessageSerializer, MessageRequestSerializer
from django.contrib.auth.models import AnonymousUser
from rest_framework_simplejwt.tokens import AccessToken
from urllib.parse import unquote


async def get_user_from_token(scope):
    """Extract and validate JWT token from WebSocket scope"""
    try:
        query_string = scope.get('query_string', b'').decode()
        token = None
        
        print(f"Query string: {query_string}")
        
        # Extract token from query string
        for param in query_string.split('&'):
            if param.startswith('token='):
                token = param.split('=', 1)[1]
                # URL decode the token in case it's encoded
                token = unquote(token)
                print(f"Token extracted (length: {len(token)})")
                break
        
        if not token:
            print("No token found in query string")
            return AnonymousUser()
        
        # Validate token
        try:
            print(f"Attempting to validate token...")
            access_token = AccessToken(token)
            user_id = access_token['user_id']
            print(f"Token valid, user_id: {user_id}")
            
            # Get user from database using database_sync_to_async
            from accounts.models import CustomUser
            try:
                @database_sync_to_async
                def get_user():
                    return CustomUser.objects.get(id=user_id)
                
                user = await get_user()
                print(f"User {user_id} authenticated from token")
                return user
            except CustomUser.DoesNotExist:
                print(f"User with id {user_id} not found in database")
                return AnonymousUser()
                
        except Exception as e:
            print(f"Token validation failed: {type(e).__name__}: {str(e)}")
            import traceback
            traceback.print_exc()
            return AnonymousUser()
    except Exception as e:
        print(f"Error in get_user_from_token: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        return AnonymousUser()


# ---------------------------------------------------------------------------
# Presence: a user is online while at least one of their chat sockets (list or
# room, from any device or tab) is open. Each socket's channel name is kept in a
# Redis set, so closing one room while the list is still open keeps them online.
# ---------------------------------------------------------------------------
_PRESENCE_TTL = 6 * 60 * 60  # stale entries (server killed mid-connection) expire
_presence_redis = None


def _presence_client():
    global _presence_redis
    if _presence_redis is None:
        import redis
        from django.conf import settings
        host, port = settings.CHANNEL_LAYERS['default']['CONFIG']['hosts'][0]
        _presence_redis = redis.Redis(host=host, port=port, socket_timeout=2)
    return _presence_redis


def _set_rooms_active(user_id, is_active):
    from django.utils import timezone
    ChatRoomMember.objects.filter(user_id=user_id).update(is_active=is_active, last_seen=timezone.now())


@database_sync_to_async
def presence_join(user_id, channel_name):
    """Record an open socket. True when the user has just come online."""
    key = f"presence:{user_id}"
    try:
        pipe = _presence_client().pipeline()
        pipe.sadd(key, channel_name)
        pipe.expire(key, _PRESENCE_TTL)
        pipe.scard(key)
        came_online = pipe.execute()[-1] == 1
    except Exception:
        came_online = True
    _set_rooms_active(user_id, True)
    return came_online


@database_sync_to_async
def presence_leave(user_id, channel_name):
    """Forget a closed socket. True when that was the user's last one (now offline)."""
    key = f"presence:{user_id}"
    try:
        client = _presence_client()
        client.srem(key, channel_name)
        went_offline = client.scard(key) == 0
    except Exception:
        went_offline = True
    if went_offline:
        _set_rooms_active(user_id, False)
    return went_offline


@database_sync_to_async
def _presence_targets(user_id):
    """Rooms the user is in, and the other members of those rooms."""
    rooms = list(ChatRoom.objects.filter(members__user_id=user_id).values_list('id', 'room_uuid'))
    peers = set(
        ChatRoomMember.objects.filter(chat_room_id__in=[r[0] for r in rooms])
        .exclude(user_id=user_id).values_list('user_id', flat=True)
    )
    return [r[1] for r in rooms], peers


async def broadcast_presence(channel_layer, user, is_active):
    """Tell everyone who shares a room with `user` that they came online or went offline."""
    from django.utils import timezone
    event = {
        "type": "user_status_changed",
        "user_id": user.id,
        "username": user.username,
        "is_premium": user.is_premium,
        "is_active": is_active,
        "last_seen": timezone.now().isoformat(),
    }
    room_uuids, peers = await _presence_targets(user.id)
    for peer_id in peers:
        await channel_layer.group_send(f"user_chats_{peer_id}", event)
    for room_uuid in room_uuids:
        await channel_layer.group_send(f"chat_{room_uuid}", event)


class ChatConsumer(AsyncWebsocketConsumer):
    """
    Real-time consumer for chat room messages
    Conversation flow:
    Handles:
    - WebSocket connection and authentication
    - Receiving new messages and broadcasting to chat room
    - Deleting messages and broadcasting deletions
    - Fetching existing messages on connection
    Demo WebSocket URL: ws://localhost:8000/ws/chats/<chat_room_id>/?token=<JWT_TOKEN>
    Demo message format for sending a new message:
        {
            "type": "chat_message",
            "content": "Hello, world!",
            "message_type": "text",
            "reply_to": null
        }
            Demo message format for deleting a message:
        {
            "type": "message_deleted",
            "message_id": 123
        }    
    """
    async def connect(self):
        """Handle WebSocket connection"""
        self.room_group_name = None  # Initialize first
        self.chat_room_id = self.scope['url_route']['kwargs']['chat_room_id']
        self.user = self.scope.get('user')
        
        # Try JWT token if scope user not available
        if not self.user or not self.user.is_authenticated:
            self.user = await get_user_from_token(self.scope)
        
        if not self.user.is_authenticated:
            await self.close(code=4003)
            return
        
        # Check access to chat room
        has_access = await self.check_chat_room_access()
        if not has_access:
            await self.close(code=4003)
            return
        
        self.room_group_name = f"chat_{self.chat_room_id}"
        
        # Add to chat room group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        
        await self.accept()

        # Mark the user online (in every room) and tell their contacts if this
        # is the first socket they have open.
        if await presence_join(self.user.id, self.channel_name):
            await broadcast_presence(self.channel_layer, self.user, True)

        # Mark all unread messages as read for this user
        await self.mark_messages_as_read()
        
        # Get updated read count
        read_count = await self.get_room_read_count()
        
        # Broadcast user online status and read count to all members
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "user_status_changed",
                "user_id": self.user.id,
                "username": self.user.username,
                "is_premium": self.user.is_premium,
                "is_active": True,
                "read_count": read_count
            }
        )
        
        # Send existing messages on connection
        await self.handle_get_messages()

    async def disconnect(self, close_code):
        """Handle WebSocket disconnection"""
        # Only an accepted connection registered presence. Leaving this room
        # makes the user offline only if no other chat socket of theirs is open.
        if getattr(self, 'room_group_name', None):
            try:
                if await presence_leave(self.user.id, self.channel_name):
                    await broadcast_presence(self.channel_layer, self.user, False)
            except Exception:
                pass  # Ignore errors if group no longer exists
        
        # Only discard if room_group_name was set (connection was accepted)
        if hasattr(self, 'room_group_name') and self.room_group_name:
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )

    async def receive(self, text_data):
        """Handle incoming WebSocket messages"""
        try:
            data = json.loads(text_data)
            message_type = data.get('type')
            
            if message_type == 'chat_message':
                await self.handle_chat_message(data)
            elif message_type == 'message_deleted':
                await self.handle_delete_message(data)
            elif message_type == 'get_messages':
                await self.handle_get_messages()
            elif message_type == 'mark_read':
                # The client has the room open and saw a new message.
                await self.mark_messages_as_read()
                await self.channel_layer.group_send(
                    self.room_group_name,
                    {"type": "messages_read", "user_id": self.user.id, "read_count": await self.get_room_read_count()}
                )
            else:
                await self.send_error("Unknown message type")
        except json.JSONDecodeError:
            await self.send_error("Invalid JSON")
        except Exception as e:
            await self.send_error(str(e))

    async def handle_get_messages(self):
        """Handle request to get messages in chat room"""
        try:
            messages = await self.get_chat_messages()
            await self.send(json.dumps({
                "type": "message_list",
                "data": messages
            }))
        except Exception as e:
            await self.send_error(str(e))

    async def handle_chat_message(self, data):
        """Handle incoming chat message"""
        content = data.get('content', '')
        image = data.get('image', None) 
        message_type = data.get('message_type', 'text')
        reply_to_id = data.get('reply_to')
        
        if message_type == 'text' and not content:
            await self.send_error("Content is required")
            return

        if await self.is_blocked_in_room():
            await self.send_error(
                "You can't send messages in this chat because one of you has blocked the other"
            )
            return

        # Create message in database
        message = await self.create_message(content, message_type, reply_to_id, image)
        
        if message:
            message_data = await self.serialize_message(message)
            
            # Get updated read count
            read_count = await self.get_room_read_count()
            
            # Broadcast to all users in chat room
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "chat_message",
                    "message": message_data,
                    "read_count": read_count
                }
            )

    async def handle_delete_message(self, data):
        """Handle message deletion"""
        message_id = data.get('message_id')
        
        success = await self.delete_message(message_id)
        
        if success:
            # Get updated read count
            read_count = await self.get_room_read_count()
            
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "message_deleted",
                    "message_id": message_id,
                    "read_count": read_count
                }
            )
            for member_id in await self.get_member_ids():
                await self.channel_layer.group_send(f"user_chats_{member_id}", {"type": "chat_list_refresh"})

    async def chat_message(self, event):
        """Broadcast chat message to WebSocket"""
        response = {
            "type": "new_message",
            "data": event['message']
        }
        # Include read count if available
        if 'read_count' in event:
            response['read_count'] = event['read_count']
        await self.send(json.dumps(response))

    async def message_deleted(self, event):
        """Broadcast message deletion"""
        response = {
            "type": "message_deleted",
            "message_id": event['message_id']
        }
        # Include read count if available
        if 'read_count' in event:
            response['read_count'] = event['read_count']
        await self.send(json.dumps(response))

    async def user_status_changed(self, event):
        """Broadcast user online/offline status"""
        response = {
            "type": "user_status_changed",
            "user_id": event['user_id'],
            "username": event['username'],
            "is_active": event['is_active'],
            "is_premium": event.get('is_premium', False)
        }
        if event.get('last_seen'):
            response['last_seen'] = event['last_seen']
        # Include read count if available
        if 'read_count' in event:
            response['read_count'] = event['read_count']
        await self.send(json.dumps(response))

    async def messages_read(self, event):
        """A member read the room's messages (sent after 'mark_read')."""
        await self.send(json.dumps({
            "type": "messages_read",
            "user_id": event['user_id'],
            "read_count": event.get('read_count'),
        }))

    @database_sync_to_async
    def get_member_ids(self):
        return list(ChatRoomMember.objects.filter(chat_room__room_uuid=self.chat_room_id).values_list('user_id', flat=True))

    @database_sync_to_async
    def get_chat_messages(self):
        """Get messages for chat room"""
        from .serializers import MessageSerializer
        try:
            chat_room = ChatRoom.objects.get(room_uuid=self.chat_room_id)
            messages = chat_room.messages.filter(is_deleted=False).select_related('sender').order_by('created_at')
            serializer = MessageSerializer(messages, many=True, context={'user': self.user})
            return serializer.data
        except ChatRoom.DoesNotExist:
            return []

    @database_sync_to_async
    def check_chat_room_access(self):
        """Check if user has access to chat room"""
        try:
            chat_room = ChatRoom.objects.get(room_uuid=self.chat_room_id)
            return chat_room.members.filter(user_id=self.user.id).exists()
        except ChatRoom.DoesNotExist:
            return False

    @database_sync_to_async
    def set_user_active(self, is_active):
        """Mark user as active or inactive in chat room"""
        try:
            from .models import ChatRoomMember
            chat_room = ChatRoom.objects.get(room_uuid=self.chat_room_id)
            member = chat_room.members.get(user_id=self.user.id)
            member.is_active = is_active
            member.save(update_fields=['is_active', 'last_seen'])
            return True
        except (ChatRoom.DoesNotExist, ChatRoomMember.DoesNotExist):
            return False

    @database_sync_to_async
    def mark_messages_as_read(self):
        """Mark all unread messages in this room as read for current user"""
        try:
            chat_room = ChatRoom.objects.get(room_uuid=self.chat_room_id)
            # Mark all unread messages not from this user as read
            unread_messages = Message.objects.filter(
                chat_room=chat_room,
                is_deleted=False,
                is_read=False
            ).exclude(sender_id=self.user.id)
            
            count = unread_messages.update(is_read=True)
            return count
        except ChatRoom.DoesNotExist:
            return 0

    @database_sync_to_async
    def get_room_read_count(self):
        """Get read count breakdown for current room"""
        try:
            chat_room = ChatRoom.objects.get(room_uuid=self.chat_room_id)
            members = chat_room.members.all()
            
            read_count = {
                "total_messages": chat_room.messages.filter(is_deleted=False).count(),
                "read_status": []
            }
            
            # Get read/unread count for each member
            for member in members:
                unread_count = Message.objects.filter(
                    chat_room=chat_room,
                    is_deleted=False,
                    is_read=False
                ).exclude(sender_id=member.user_id).count()
                
                read_count["read_status"].append({
                    "user_id": member.user_id,
                    "username": member.user.username,
                    "unread_count": unread_count
                })
            
            return read_count
        except ChatRoom.DoesNotExist:
            return {}

    @database_sync_to_async
    def is_blocked_in_room(self):
        """True if the sender and another member of this room have blocked each other."""
        chat_room = ChatRoom.objects.filter(room_uuid=self.chat_room_id).first()
        return bool(chat_room and chat_room.has_block_with(self.user))

    @database_sync_to_async
    def create_message(self, content, message_type, reply_to_id=None, image=None):
        """Create a message in the database"""
        try:
            chat_room = ChatRoom.objects.get(room_uuid=self.chat_room_id)

            if image:
                image = base64_to_image(image)  # Convert base64 string to InMemoryUploadedFile
            
            reply_to = None
            if reply_to_id:
                reply_to = Message.objects.get(id=reply_to_id, chat_room=chat_room)
            
            message = Message.objects.create(
                chat_room=chat_room,
                sender_id=self.user.id,
                message_type=message_type,
                content=content,
                reply_to=reply_to,
                image=image
            )
            return message
        except Exception as e:
            return None

    @database_sync_to_async
    def delete_message(self, message_id):
        """Delete a message (soft delete)"""
        try:
            message = Message.objects.get(id=message_id, sender_id=self.user.id)
            message.is_deleted = True
            message.save()
            return True
        except Message.DoesNotExist:
            return False

    @database_sync_to_async
    def serialize_message(self, message):
        """Serialize message for broadcast"""
        serializer = MessageSerializer(message, context={'user': self.user})
        return serializer.data

    async def send_error(self, message):
        """Send error message"""
        await self.send(json.dumps({
            "type": "error",
            "message": message
        }))


class ChatListConsumer(AsyncWebsocketConsumer):
    """Real-time consumer for chat list updates"""
    async def connect(self):
        """Handle WebSocket connection"""
        self.user = self.scope.get("user")
        
        # Try JWT token if scope user not available
        if not self.user or not self.user.is_authenticated:
            self.user = await get_user_from_token(self.scope)
        
        if not self.user.is_authenticated:
            await self.close(code=4003)  # 4003 = Unauthorized
            return
        
        self.room_group_name = f"user_chats_{self.user.id}"
        
        # Add to user's chat group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        
        await self.accept()

        # Mark user as online in all chat rooms; tell contacts if just came online
        if await presence_join(self.user.id, self.channel_name):
            await broadcast_presence(self.channel_layer, self.user, True)
        
        # Send initial chat list
        chat_list = await self.get_user_chats()
        await self.send(json.dumps({
            "type": "chat_list",
            "data": chat_list
        }))

    async def disconnect(self, close_code):
        """Handle WebSocket disconnection"""
        # Offline only once the user's last chat socket closes
        if getattr(self, 'room_group_name', None):
            try:
                if await presence_leave(self.user.id, self.channel_name):
                    await broadcast_presence(self.channel_layer, self.user, False)
            except Exception:
                pass

        # Only discard if room_group_name was set (connection was accepted)
        if hasattr(self, 'room_group_name') and self.room_group_name:
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )

    async def receive(self, text_data):
        """{"type": "get_chats"} re-sends the full chat list."""
        try:
            data = json.loads(text_data)
        except json.JSONDecodeError:
            return
        if data.get('type') == 'get_chats':
            await self.chat_list_refresh({})

    async def chat_list_refresh(self, event):
        """Something changed (deleted message, accepted request): send the whole list again."""
        await self.send(json.dumps({
            "type": "chat_list",
            "data": await self.get_user_chats()
        }))

    async def chat_list_message(self, event):
        """A message was sent in one of the user's rooms (from the Message post_save signal)."""
        response = {"type": "new_message", "data": event['message']}
        if 'read_count' in event:
            response['read_count'] = event['read_count']
        await self.send(json.dumps(response))

    async def user_status_changed(self, event):
        """A contact came online or went offline."""
        await self.send(json.dumps({
            "type": "user_status_changed",
            "user_id": event['user_id'],
            "username": event['username'],
            "is_active": event['is_active'],
            "is_premium": event.get('is_premium', False),
            "last_seen": event.get('last_seen'),
        }))

    async def new_chat(self, event):
        """Broadcast new chat to user"""
        await self.send(json.dumps({
            "type": "new_chat",
            "data": event['data']
        }))

    @database_sync_to_async
    def get_user_chats(self):
        """Get all chats for user"""
        from .serializers import ChatRoomSerializer
        
        chat_requests = MessageRequest.objects.filter(
            receiver_id=self.user.id,
            status='pending'
        ).select_related('sender', 'chat_room').order_by('-created_at')

        chat_rooms = ChatRoom.objects.filter(
            members__user_id=self.user.id
        ).select_related('created_by').prefetch_related('members').distinct().order_by('-created_at').exclude(id__in=chat_requests.values_list('chat_room_id', flat=True))
        
        serializer = ChatRoomSerializer(chat_rooms, many=True, context={'user': self.user})
        return serializer.data

    @database_sync_to_async
    def set_user_active_all_rooms(self, is_active):
        """Mark user as active/inactive in all chat rooms they're a member of"""
        ChatRoomMember.objects.filter(user_id=self.user.id).update(is_active=is_active)


class MessageRequestConsumer(AsyncWebsocketConsumer):
    """Real-time consumer for message request updates"""
    async def connect(self):
        """Handle WebSocket connection"""
        print(f"MessageRequestConsumer connect called, scope query_string: {self.scope.get('query_string', b'')}")
        
        # Authenticate user from JWT token in query string
        self.user = await get_user_from_token(self.scope)
        
        print(f"Authenticated user: {self.user}, is_authenticated: {self.user.is_authenticated}")
        
        if not self.user.is_authenticated:
            print("Unauthenticated user tried to connect to MessageRequestConsumer, closing connection")
            await self.close(code=4003)  # 4003 = Unauthorized
            return
        
        print(f"User {self.user.id} authenticated, setting up group")
        self.room_group_name = f"message_requests_{self.user.id}"
        
        # Add to message request group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        
        await self.accept()
        
        # Send initial pending requests
        requests = await self.get_pending_requests()
        await self.send(json.dumps({
            "type": "message_requests",
            "data": requests
        }))

    async def disconnect(self, close_code):
        """Handle WebSocket disconnection"""
        # Only discard if room_group_name was set (connection was accepted)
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
            
            if action == 'get_pending_requests':
                requests = await self.get_pending_requests()
                await self.send(json.dumps({
                    "type": "message_requests",
                    "data": requests
                }))
            elif action == 'accept_request':
                await self.handle_accept_request(data)
            elif action == 'reject_request':
                await self.handle_reject_request(data)
            else:
                await self.send_error("Unknown action")
        except json.JSONDecodeError:
            await self.send_error("Invalid JSON")

    async def handle_accept_request(self, data):
        """Handle accept message request"""
        request_id = data.get('request_id')
        success = await self.accept_message_request(request_id)
        
        if success:
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "request_accepted",
                    "request_id": request_id
                }
            )

    async def handle_reject_request(self, data):
        """Handle reject message request"""
        request_id = data.get('request_id')
        success = await self.reject_message_request(request_id)
        
        if success:
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "request_rejected",
                    "request_id": request_id
                }
            )

    async def new_message_request(self, event):
        """Broadcast new message request from signal"""
        await self.send(json.dumps({
            "type": "new_message_request",
            "message_request_id": event.get('message_request_id'),
            "sender_id": event.get('sender_id'),
            "sender_username": event.get('sender_username'),
            "sender_image": event.get('sender_image'),
            "content": event.get('content'),
            "created_at": event.get('created_at')
        }))

    async def message_request_update(self, event):
        """Broadcast message request status update from signal"""
        await self.send(json.dumps({
            "type": "message_request_update",
            "message_request_id": event.get('message_request_id'),
            "status": event.get('status'),
            "updated_at": event.get('updated_at')
        }))

    async def new_request(self, event):
        """Broadcast new message request"""
        await self.send(json.dumps({
            "type": "new_request",
            "data": event.get('data')
        }))

    async def request_accepted(self, event):
        """Broadcast request acceptance"""
        await self.send(json.dumps({
            "type": "request_accepted",
            "request_id": event['request_id']
        }))

    async def request_rejected(self, event):
        """Broadcast request rejection"""
        await self.send(json.dumps({
            "type": "request_rejected",
            "request_id": event['request_id']
        }))

    @database_sync_to_async
    def get_pending_requests(self):
        """Get pending message requests"""
        from .models import MessageRequest
        requests = MessageRequest.objects.filter(
            receiver_id=self.user.id,
            status='pending'
        ).select_related('sender').order_by('-created_at')
        
        serializer = MessageRequestSerializer(requests, many=True, context={'user': self.user})
        return serializer.data

    @database_sync_to_async
    def accept_message_request(self, request_id):
        """Accept a message request"""
        try:
            from .models import MessageRequest
            msg_request = MessageRequest.objects.get(id=request_id, receiver_id=self.user.id)
            msg_request.status = 'accepted'
            msg_request.save()
            return True
        except MessageRequest.DoesNotExist:
            return False

    @database_sync_to_async
    def reject_message_request(self, request_id):
        """Reject a message request"""
        try:
            from .models import MessageRequest
            msg_request = MessageRequest.objects.get(id=request_id, receiver_id=self.user.id)
            msg_request.status = 'rejected'
            msg_request.save()
            return True
        except MessageRequest.DoesNotExist:
            return False

    async def send_error(self, message):
        """Send error message"""
        await self.send(json.dumps({
            "type": "error",
            "message": message
        }))
