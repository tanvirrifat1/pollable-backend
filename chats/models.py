from django.db import models


class ChatRoom(models.Model):
    room_uuid = models.CharField(max_length=255, unique=True)
    created_by = models.ForeignKey('accounts.CustomUser', on_delete=models.CASCADE, related_name='created_chat_rooms')
    is_group = models.BooleanField(default=False)
    image = models.ImageField(upload_to='chat_room_images/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"ChatRoom {self.id} - {'Group' if self.is_group else 'Private'}"

    def has_block_with(self, user):
        """True if `user` and any other member of this room have blocked each other (either way)."""
        from django.db.models import Q
        other_ids = self.members.exclude(user=user).values_list('user_id', flat=True)
        return UserBlock.objects.filter(
            Q(blocker=user, blocked_user_id__in=other_ids) |
            Q(blocker_id__in=other_ids, blocked_user=user)
        ).exists()

class ChatRoomMember(models.Model):
    chat_room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name='members')
    user = models.ForeignKey('accounts.CustomUser', on_delete=models.CASCADE, related_name='chat_rooms')
    joined_at = models.DateTimeField(auto_now_add=True)
    is_admin = models.BooleanField(default=False)
    is_active = models.BooleanField(default=False)  # Track if user is currently connected
    last_seen = models.DateTimeField(auto_now=True)  # Track last activity

    class Meta:
        unique_together = ('chat_room', 'user')

    def __str__(self):
        return f"User {self.user.id} in ChatRoom {self.chat_room.id} - {'Admin' if self.is_admin else 'Member'} - {'Active' if self.is_active else 'Inactive'}"


class Message(models.Model):
    MESSAGE_TYPE_CHOICES = [
        ('text', 'Text'),
        ('image', 'Image'),
    ]

    chat_room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey('accounts.CustomUser', on_delete=models.CASCADE, related_name='sent_messages')
    message_type = models.CharField(max_length=20, choices=MESSAGE_TYPE_CHOICES)
    content = models.TextField(blank=True, null=True)
    image = models.ImageField(upload_to='message_images/', blank=True, null=True)
    reply_to = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='replies')
    created_at = models.DateTimeField(auto_now_add=True)
    is_deleted = models.BooleanField(default=False)
    is_read = models.BooleanField(default=False)

    def __str__(self):
        return f"Message {self.id} in ChatRoom {self.chat_room.id} by User {self.sender.id}"


class MessageRequest(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
    ]

    sender = models.ForeignKey('accounts.CustomUser', on_delete=models.CASCADE, related_name='sent_message_requests')
    receiver = models.ForeignKey('accounts.CustomUser', on_delete=models.CASCADE, related_name='received_message_requests')
    chat_room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, null=True, blank=True, related_name='message_requests')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    has_messaged = models.BooleanField(default=False)  # Track if they've exchanged messages
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('sender', 'receiver')

    def __str__(self):
        return f"MessageRequest {self.id} from User {self.sender.id} to User {self.receiver.id} - Status: {self.status}"


class UserBlock(models.Model):
    """Model to track blocked users"""
    blocker = models.ForeignKey('accounts.CustomUser', on_delete=models.CASCADE, related_name='blocking_users')
    blocked_user = models.ForeignKey('accounts.CustomUser', on_delete=models.CASCADE, related_name='blocked_by_users')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('blocker', 'blocked_user')

    def __str__(self):
        return f"User {self.blocker.id} blocked User {self.blocked_user.id}"