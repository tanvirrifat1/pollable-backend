from coverage import data
from proto import message
from rest_framework import status
from rest_framework.decorators import APIView
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.db.models import Q
import uuid

from votely_backend.api.response import ApiResponse
from .models import ChatRoom, ChatRoomMember, Message, MessageRequest, UserBlock
from .serializers import (
    ChatRoomSerializer, MessageSerializer, MessageRequestSerializer,
    UserBlockSerializer, UserMinimalSerializer
)
from accounts.models import CustomUser


class ChatListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Get all chat rooms for the authenticated user"""
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 10))
        search = request.query_params.get('search', '')

        # Get chat rooms where user is a member
        chat_rooms = ChatRoom.objects.filter(
            members__user=request.user
        ).select_related('created_by').prefetch_related('members').distinct()

        if search:
            chat_rooms = chat_rooms.filter(
                Q(created_by__username__icontains=search) |
                Q(room_uuid__icontains=search)
            )

        chat_rooms = chat_rooms.order_by('-created_at')

        total_count = chat_rooms.count()
        start = (page - 1) * page_size
        end = start + page_size

        serializer = ChatRoomSerializer(chat_rooms[start:end], many=True)

        return ApiResponse.success(
            data={
                'chats': serializer.data,
                'pagination': {
                    'page': page,
                    'page_size': page_size,
                    'total': total_count,
                    'pages': (total_count + page_size - 1) // page_size
                }
            },
            message="Chat rooms retrieved successfully",
            status_code=status.HTTP_200_OK
        )


class MessageListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, chat_room_id):
        """Get messages in a chat room"""
        chat_room = get_object_or_404(ChatRoom, room_uuid=chat_room_id)

        # Check if user is member of chat room
        if not chat_room.members.filter(user=request.user).exists():
            return ApiResponse.error(
                message="You are not a member of this chat room",
                status_code=status.HTTP_403_FORBIDDEN
            )

        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 20))
        search = request.query_params.get('search', '')

        messages = chat_room.messages.filter(is_deleted=False).select_related('sender')

        if search:
            messages = messages.filter(content__icontains=search)

        messages = messages.order_by('-created_at')

        total_count = messages.count()
        start = (page - 1) * page_size
        end = start + page_size

        serializer = MessageSerializer(messages[start:end], many=True, context={'request': request})

        return ApiResponse.success(
            data={
                'messages': serializer.data,
                'pagination': {
                    'page': page,
                    'page_size': page_size,
                    'total': total_count,
                    'pages': (total_count + page_size - 1) // page_size
                }
            },
            message="Messages retrieved successfully",
            status_code=status.HTTP_200_OK
        )


class SendMessageView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, chat_room_id):
        """Send a message in a chat room"""
        from .utils import handle_message_sent
        
        chat_room = get_object_or_404(ChatRoom, id=chat_room_id)

        # Check if user is member of chat room
        if not chat_room.members.filter(user=request.user).exists():
            return ApiResponse.error(
                message="You are not a member of this chat room",
                status_code=status.HTTP_403_FORBIDDEN
            )

        if chat_room.has_block_with(request.user):
            return ApiResponse.error(
                message="You can't send messages in this chat because one of you has blocked the other",
                status_code=status.HTTP_403_FORBIDDEN
            )

        message_type = request.data.get('message_type', 'text')
        content = request.data.get('content', '')
        image = request.FILES.get('image')
        reply_to_id = request.data.get('reply_to')

        if message_type == 'text' and not content:
            return ApiResponse.error(
                message="Content is required for text messages",
                status_code=status.HTTP_400_BAD_REQUEST
            )

        reply_to = None
        if reply_to_id:
            reply_to = get_object_or_404(Message, id=reply_to_id, chat_room=chat_room)

        message = Message.objects.create(
            chat_room=chat_room,
            sender=request.user,
            message_type=message_type,
            content=content,
            image=image,
            reply_to=reply_to
        )

        # Handle message request logic - auto-accept/create request
        # Get the receiver (the other member of the chat room)
        other_members = chat_room.members.exclude(user=request.user)
        if other_members.exists():
            receiver = other_members.first().user
            handle_message_sent(request.user, receiver, chat_room)

        serializer = MessageSerializer(message, context={'request': request})

        return ApiResponse.success(
            data=serializer.data,
            message="Message sent successfully",
            status_code=status.HTTP_201_CREATED
        )


class MessageRequestListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Get message requests for authenticated user"""
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 10))
        status_filter = request.query_params.get('status', 'pending')

        message_requests = MessageRequest.objects.filter(
            receiver=request.user,
            status=status_filter
        ).select_related('sender').order_by('-created_at')

        total_count = message_requests.count()
        start = (page - 1) * page_size
        end = start + page_size

        serializer = MessageRequestSerializer(message_requests[start:end], many=True, context={'request': request})

        return ApiResponse.success(
            data={
                'requests': serializer.data,
                'pagination': {
                    'page': page,
                    'page_size': page_size,
                    'total': total_count,
                    'pages': (total_count + page_size - 1) // page_size
                }
            },
            message="Message requests retrieved successfully",
            status_code=status.HTTP_200_OK
        )

    def post(self, request):
        """Send a message request to a user"""
        from social.utils import create_message_request_notification
        from .utils import check_can_message_freely, prevent_reciprocal_request
        
        receiver_id = request.data.get('receiver_id')
        if not receiver_id:
            return ApiResponse.error(
                message="receiver_id is required",
                status_code=status.HTTP_400_BAD_REQUEST
            )

        receiver = get_object_or_404(CustomUser, id=receiver_id)

        # Check if already blocked
        if UserBlock.objects.filter(blocker=receiver, blocked_user=request.user).exists():
            return ApiResponse.error(
                message="You are blocked by this user",
                status_code=status.HTTP_403_FORBIDDEN
            )

        # A follow in either direction lets them message freely: no request is
        # needed, but the app still needs a room to open the conversation.
        if check_can_message_freely(request.user, receiver):
            chat_room = ChatRoom.objects.filter(
                is_group=False,
                members__user=request.user
            ).filter(
                members__user=receiver
            ).first()
            if not chat_room:
                chat_room = ChatRoom.objects.create(
                    room_uuid=str(uuid.uuid4()),
                    created_by=request.user,
                    is_group=False
                )
                ChatRoomMember.objects.create(chat_room=chat_room, user=request.user)
                ChatRoomMember.objects.create(chat_room=chat_room, user=receiver)
            return ApiResponse.success(
                data={'chat_room_uuid': chat_room.room_uuid, 'is_new_request': False},
                message="You can message this user directly",
                status_code=status.HTTP_200_OK
            )

        # Check if reciprocal request exists (prevent sending request if one is already pending)
        reciprocal_request = prevent_reciprocal_request(request.user, receiver)
        if reciprocal_request:
            return ApiResponse.error(
                message="A request from this user to you already exists",
                status_code=status.HTTP_400_BAD_REQUEST
            )

        chat_room = ChatRoom.objects.filter(
            is_group=False,
            members__user=request.user
        ).filter(
            members__user=receiver
        ).first()

        # Check if request already exists
        existing_request = MessageRequest.objects.filter(
            sender=request.user,
            receiver=receiver
        ).first()

        if not chat_room:
            # Create or get chat room
            chat_room = ChatRoom.objects.create(
                room_uuid=str(uuid.uuid4()),
                created_by=request.user,
                is_group=False
            )
            ChatRoomMember.objects.create(chat_room=chat_room, user=request.user)
            ChatRoomMember.objects.create(chat_room=chat_room, user=receiver)

        if not existing_request and not chat_room.messages.exists():
            # The post_save signal sends the notification.
            message_request = MessageRequest.objects.create(
                sender=request.user,
                receiver=receiver,
                chat_room=chat_room
            )

        data = {}
        data['chat_room_uuid'] = chat_room.room_uuid
        data['is_new_request'] = not existing_request and not chat_room.messages.exists()
        return ApiResponse.success(
            data=data,
            message=f"Message {"request" if existing_request else "sent"} successfully",
            status_code=status.HTTP_201_CREATED
        )


class AcceptMessageRequestView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, request_id):
        """Accept a message request"""
        message_request = get_object_or_404(MessageRequest, id=request_id)

        if message_request.receiver != request.user:
            return ApiResponse.error(
                message="You are not the receiver of this request",
                status_code=status.HTTP_403_FORBIDDEN
            )

        message_request.status = 'accepted'
        message_request.save()

        serializer = MessageRequestSerializer(message_request)

        return ApiResponse.success(
            data=serializer.data,
            message="Message request accepted",
            status_code=status.HTTP_200_OK
        )


class RejectMessageRequestView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, request_id):
        """Reject a message request"""
        message_request = get_object_or_404(MessageRequest, id=request_id)

        if message_request.receiver != request.user:
            return ApiResponse.error(
                message="You are not the receiver of this request",
                status_code=status.HTTP_403_FORBIDDEN
            )

        message_request.status = 'rejected'
        message_request.save()

        serializer = MessageRequestSerializer(message_request)

        return ApiResponse.success(
            data=serializer.data,
            message="Message request rejected",
            status_code=status.HTTP_200_OK
        )


class DeleteMessageRequestView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, request_id):
        """Delete a message request"""
        message_request = get_object_or_404(MessageRequest, id=request_id)

        if message_request.sender != request.user and message_request.receiver != request.user:
            return ApiResponse.error(
                message="You cannot delete this request",
                status_code=status.HTTP_403_FORBIDDEN
            )

        message_request.delete()

        return ApiResponse.success(
            message="Message request deleted",
            status_code=status.HTTP_204_NO_CONTENT
        )
    
class DeleteChatView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, chat_room_id):
        """Delete a chat room"""
        chat_room = get_object_or_404(ChatRoom, id=chat_room_id)

        # Only a member of the conversation may delete it.
        if not ChatRoomMember.objects.filter(chat_room=chat_room, user=request.user).exists():
            return ApiResponse.error(
                message="You can only delete your own conversations",
                status_code=status.HTTP_403_FORBIDDEN
            )

        member_ids = list(chat_room.members.values_list('user_id', flat=True))
        chat_room.delete()

        # Drop the conversation from every member's open chat list.
        from asgiref.sync import async_to_sync
        from channels.layers import get_channel_layer
        channel_layer = get_channel_layer()
        if channel_layer:
            for user_id in member_ids:
                try:
                    async_to_sync(channel_layer.group_send)(f"user_chats_{user_id}", {"type": "chat_list_refresh"})
                except Exception:
                    pass

        return ApiResponse.success(
            message="Chat room deleted",
            status_code=status.HTTP_200_OK
        )

class BlockUserListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Get list of users blocked by authenticated user"""
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 10))

        blocks = UserBlock.objects.filter(blocker=request.user).select_related('blocked_user').order_by('-created_at')

        total_count = blocks.count()
        start = (page - 1) * page_size
        end = start + page_size

        serializer = UserBlockSerializer(blocks[start:end], many=True, context={'request': request})

        return ApiResponse.success(
            data={
                'blocks': serializer.data,
                'pagination': {
                    'page': page,
                    'page_size': page_size,
                    'total': total_count,
                    'pages': (total_count + page_size - 1) // page_size
                }
            },
            message="Blocked users retrieved successfully",
            status_code=status.HTTP_200_OK
        )



class BlockUserView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, user_id):
        """Block a user"""
        blocked_user = get_object_or_404(CustomUser, id=user_id)

        if blocked_user == request.user:
            return ApiResponse.error(
                message="You cannot block yourself",
                status_code=status.HTTP_400_BAD_REQUEST
            )

        block, created = UserBlock.objects.get_or_create(
            blocker=request.user,
            blocked_user=blocked_user
        )

        if created:
            # Delete any existing message requests between them
            MessageRequest.objects.filter(
                Q(sender=request.user, receiver=blocked_user) |
                Q(sender=blocked_user, receiver=request.user)
            ).delete()

            serializer = UserBlockSerializer(block)
            return ApiResponse.success(
                data=serializer.data,
                message="User blocked successfully",
                status_code=status.HTTP_201_CREATED
            )
        else:
            return ApiResponse.error(
                message="User already blocked",
                status_code=status.HTTP_400_BAD_REQUEST
            )


class UnblockUserView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, user_id):
        """Unblock a user"""
        blocked_user = get_object_or_404(CustomUser, id=user_id)

        block = get_object_or_404(
            UserBlock,
            blocker=request.user,
            blocked_user=blocked_user
        )

        block.delete()

        return ApiResponse.success(
            message="User unblocked successfully",
            status_code=status.HTTP_200_OK
        )


class SearchMessageView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Search messages"""
        search_query = request.query_params.get('q', '').strip()
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 20))

        if not search_query:
            return ApiResponse.error(
                message="Search query is required",
                status_code=status.HTTP_400_BAD_REQUEST
            )

        # Get only messages from chat rooms user is member of
        chat_rooms = ChatRoom.objects.filter(
            members__user=request.user
        ).values_list('id', flat=True).distinct()
        
        # Search in message content and sender username
        messages = Message.objects.filter(
            chat_room_id__in=chat_rooms,
            is_deleted=False
        ).filter(
            Q(content__icontains=search_query) |
            Q(sender__username__icontains=search_query) |
            Q(sender__name__icontains=search_query)
        ).select_related('sender', 'chat_room').order_by('-created_at')

        total_count = messages.count()
        start = (page - 1) * page_size
        end = start + page_size

        serializer = MessageSerializer(messages[start:end], many=True, context={'request': request})

        return ApiResponse.success(
            data={
                'messages': serializer.data,
                'pagination': {
                    'page': page,
                    'page_size': page_size,
                    'total': total_count,
                    'pages': (total_count + page_size - 1) // page_size
                }
            },
            message="Messages found" if total_count > 0 else "No messages found",
            status_code=status.HTTP_200_OK
        )
