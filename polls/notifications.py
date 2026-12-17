from django.db import models
from django.conf import settings


class Notification(models.Model):
    """Real-time notifications for user interactions"""
    
    NOTIFICATION_TYPES = [
        ('vote', 'Vote'),
        ('react', 'Reaction'),
        ('comment', 'Comment'),
        ('boost', 'Poll Boosted'),
        ('follow', 'New Follower'),
        ('reply', 'Comment Reply'),
    ]
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='poll_notifications')
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    
    # The user who triggered this notification
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='actions')
    
    # Related poll
    poll = models.ForeignKey('polls.Poll', on_delete=models.CASCADE, related_name='notifications', null=True, blank=True)
    
    # Related interaction
    interaction = models.ForeignKey('polls.PollInteraction', on_delete=models.CASCADE, null=True, blank=True)
    
    # Message content
    message = models.CharField(max_length=255)
    
    # Status
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    metadata = models.JSONField(default=dict, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.email} - {self.notification_type}"
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'is_read']),
            models.Index(fields=['user', 'created_at']),
        ]


class FeedViewTracking(models.Model):
    """Track which users are viewing the feed for real-time updates"""
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='feed_views')
    poll = models.ForeignKey('polls.Poll', on_delete=models.CASCADE, null=True, blank=True)
    
    # Whether they're viewing poll details or general feed
    view_type = models.CharField(
        max_length=20,
        choices=[
            ('feed', 'General Feed'),
            ('poll_detail', 'Poll Details'),
            ('trending', 'Trending'),
            ('boosted', 'Boosted Polls'),
        ],
        default='feed'
    )
    
    # How many users are viewing this poll
    viewer_count = models.PositiveIntegerField(default=0)
    
    # Last activity
    viewed_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.email} viewing {self.view_type}"
    
    class Meta:
        unique_together = ['user', 'poll', 'view_type']
        ordering = ['-viewed_at']
