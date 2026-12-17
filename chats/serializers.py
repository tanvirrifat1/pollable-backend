from rest_framework import serializers
from .models import ChatRoom, ChatRoomMember, Message, MessageRequest, UserBlock
from accounts.models import CustomUser
from django.conf import settings


class UserMinimalSerializer(serializers.ModelSerializer):
    full_image = serializers.SerializerMethodField()
    class Meta:
        model = CustomUser
        fields = ['id', 'username', 'name', 'phone', 'image', 'full_image', 'is_premium']
        read_only_fields = ['id', 'username', 'phone', 'full_image', 'is_premium']

    def get_full_image(self, obj):
        if obj.image:
            return f"{settings.BASE_URL}{obj.image.url}"
        return None

from django.db.models import Q
class MessageSerializer(serializers.ModelSerializer):

    sender_info = serializers.SerializerMethodField()
    receiver_info = serializers.SerializerMethodField()
    reply_to_data = serializers.SerializerMethodField()
    chat_room_uuid = serializers.CharField(source='chat_room.room_uuid', read_only=True)
    is_blocked = serializers.SerializerMethodField()
    unblock_button = serializers.SerializerMethodField() 
    full_image = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = [
            'id', 'chat_room_uuid', 'sender', 'sender_info', 'receiver_info', 'message_type', 'content', 'image', 'reply_to', 'reply_to_data', 'full_image',
            'created_at', 'is_deleted', 'is_blocked', 'unblock_button',
        ]
        read_only_fields = ['id', 'sender', 'is_blocked', 'created_at']

    def get_reply_to_data(self, obj):
        if obj.reply_to:
            return {
                'id': obj.reply_to.id,
                'content': obj.reply_to.content,
                'sender': obj.reply_to.sender.username
            }
        return None
                        
    def get_sender_full_image(self, obj):
        if obj.sender.image:
            return f"{settings.BASE_URL}{obj.sender.image.url}"
        return None
    
    
    def get_sender_info(self, obj):
        return {
            'id': obj.sender.id,
            'username': obj.sender.username,
            'name': obj.sender.name,
            'image': obj.sender.image.url if obj.sender.image else None,
            'full_image': self.get_sender_full_image(obj),
            'is_premium': obj.sender.is_premium
        }
    
    def get_receiver_info(self, obj):
        # Get the chat room members excluding the sender
        members = obj.chat_room.members.exclude(user=obj.sender)
        if members.exists():
            receiver = members.first().user
            # Build full_image URL directly from receiver's image
            full_image = None
            if receiver.image:
                full_image = f"{settings.BASE_URL}{receiver.image.url}"
            
            return {
                'id': receiver.id,
                'username': receiver.username,
                'name': receiver.name,
                'image': receiver.image.url if receiver.image else None,
                'full_image': full_image,
                'is_premium': receiver.is_premium
            }
        return None
    
    def get_full_image(self, obj):
        if obj.image:
            return f"{settings.BASE_URL}{obj.image.url}"
        return None
    
    def get_is_blocked(self, obj):
        user = self.context.get('user')
        if not user or not user.is_authenticated:
            return False
        
        
        # Check if the sender is blocked by the receiver (current user)
        user = self.context.get('user')
        another_user = obj.sender if obj.sender != user else obj.chat_room.members.exclude(user=obj.sender).first().user
        return UserBlock.objects.filter(Q(blocker=another_user, blocked_user=user) or Q(blocker=user, blocked_user=another_user)).exists()


    def get_unblock_button(self, obj):
        user = self.context.get('user')
        if not user or not user.is_authenticated:
            return False

        # Check if the current user has blocked the sender
        another_user = obj.sender if obj.sender != user else obj.chat_room.members.exclude(user=obj.sender).first().user
        return UserBlock.objects.filter(Q(blocker=user, blocked_user=another_user)).exists()

    
    
class ChatRoomMemberSerializer(serializers.ModelSerializer):
    user_data = UserMinimalSerializer(source='user', read_only=True)
    class Meta:
        model = ChatRoomMember
        fields = ['id', 'user', 'user_data', 'is_admin', 'is_active', 'joined_at', 'last_seen']
        read_only_fields = ['is_active', 'last_seen']


class ChatRoomSerializer(serializers.ModelSerializer):
    members = ChatRoomMemberSerializer(many=True, read_only=True)
    last_message = serializers.SerializerMethodField()
    creator_username = serializers.CharField(source='created_by.username', read_only=True)
    creator_name = serializers.CharField(source='created_by.name', read_only=True)
    full_image = serializers.SerializerMethodField()
    read_info = serializers.SerializerMethodField()

    class Meta:
        model = ChatRoom
        fields = [
            'id', 'room_uuid', 'created_by', 'creator_username', 'creator_name', 'is_group',
            'image', 'full_image', 'created_at', 'members', 'last_message', 'read_info'
        ]
        read_only_fields = ['id', 'room_uuid', 'read_info', 'created_at']

    def get_last_message(self, obj):
        last_message = obj.messages.filter(is_deleted=False).order_by('-created_at').first()
        if last_message:
            return MessageSerializer(last_message, context=self.context).data
        return None

    def get_full_image(self, obj):
        if obj.image:
            return f"{settings.BASE_URL}{obj.image.url}"
        return None


    def get_read_info(self, obj):
        user = self.context.get('user')
        if not user or not user.is_authenticated:
            return {'unread_count': 0, 'status': 'read'}

        # Count unread messages for the current user in this chat room
        unread_message_count = obj.messages.filter(is_deleted=False).exclude(sender=user).filter(is_read=False).count()
        if unread_message_count > 0:
            return {'unread_count': unread_message_count, 'status': 'unread'}
        else:
            return {'unread_count': 0, 'status': 'read'}
class MessageRequestSerializer(serializers.ModelSerializer):
    sender_data = UserMinimalSerializer(source='sender', read_only=True)
    receiver_data = UserMinimalSerializer(source='receiver', read_only=True)
    chat_room_uuid = serializers.CharField(source='chat_room.room_uuid', read_only=True)
    chat_room_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = MessageRequest
        fields = [
            'id', 'sender', 'sender_data', 'receiver', 'receiver_data',
            'chat_room_uuid', 'chat_room_id', 'status', 'created_at'
        ]
        read_only_fields = ['id', 'sender', 'created_at']
    


class UserBlockSerializer(serializers.ModelSerializer):
    blocked_user_data = UserMinimalSerializer(source='blocked_user', read_only=True)

    class Meta:
        model = UserBlock
        fields = ['id', 'blocker', 'blocked_user', 'blocked_user_data', 'created_at']
        read_only_fields = ['id', 'blocker', 'created_at']
