from django.db import models


class UserRelationship(models.Model):
    RELATIONSHIP_TYPE_CHOICES = [
        ('follow', 'Follow'),
        ('block', 'Block'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('active', 'Active'),
    ]

    sender = models.ForeignKey('accounts.CustomUser', on_delete=models.CASCADE, related_name='sent_relationships')
    receiver = models.ForeignKey('accounts.CustomUser', on_delete=models.CASCADE, related_name='received_relationships')
    type = models.CharField(max_length=20, choices=RELATIONSHIP_TYPE_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('sender', 'receiver', 'type')

    def __str__(self):
        return f"{self.sender} - {self.type} - {self.receiver}"


class Activity(models.Model):
    ACTIVITY_TYPE_CHOICES = [
        ('poll_vote', 'Poll Vote'),
        ('poll_comment', 'Poll Comment'),
        ('poll_react', 'Poll React'),
        ('poll_report', 'Poll Report'),
        ('message_request', 'Message Request'),
        ('message', 'Message'),
        ('follow', 'Follow'),
        ('mention', 'Mention'),
    ]

    actor = models.ForeignKey('accounts.CustomUser', on_delete=models.CASCADE, related_name='activities')
    receiver = models.ForeignKey('accounts.CustomUser', on_delete=models.CASCADE, related_name='received_activities')
    poll = models.ForeignKey('polls.Poll', on_delete=models.CASCADE, null=True, blank=True)
    message = models.ForeignKey('chats.Message', on_delete=models.CASCADE, null=True, blank=True)
    chat_room = models.ForeignKey('chats.ChatRoom', on_delete=models.CASCADE, null=True, blank=True)
    type = models.CharField(max_length=20, choices=ACTIVITY_TYPE_CHOICES)
    content = models.TextField(blank=True, null=True)
    is_deleted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.actor} - {self.type} - {self.created_at}"



class Notification(models.Model):
    NOTIFICATION_TYPE_CHOICES = [
        ('follow', 'Follow'),
        ('poll_vote', 'Poll Vote'),
        ('poll_comment', 'Poll Comment'),
        ('poll_react', 'Poll React'),
        ('poll_report', 'Poll Report'),
        ('message_request', 'Message Request'),
        ('follow_request', 'Follow Request'),
        ('message', 'Message'),
        ('mention', 'Mention'),
    ]

    user = models.ForeignKey('accounts.CustomUser', on_delete=models.CASCADE, related_name='notifications')
    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name='notifications', null=True, blank=True)
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPE_CHOICES, default='follow')
    title = models.CharField(max_length=255, null=True, blank=True)
    body = models.TextField(null=True, blank=True)
    is_read = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Notification for {self.user} - {self.notification_type}"


class DeviceToken(models.Model):
    user = models.ForeignKey('accounts.CustomUser', on_delete=models.CASCADE, related_name='device_tokens')
    token = models.TextField(unique=True)
    device_type = models.CharField(
        max_length=20,
        choices=[('ios', 'iOS'), ('android', 'Android'), ('web', 'Web')],
        default='android'
    )
    device_name = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'token')

    def __str__(self):
        return f"{self.user} - {self.device_type} - {self.device_name}"
