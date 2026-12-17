from .models import Notification, Activity
from .firebase import send_push_notification
import logging

logger = logging.getLogger(__name__)


def create_notification(user, activity=None, title=None, body=None, notification_type='activity', send_push=True):
    """
    Create a notification for a user and optionally send push notification
    
    Args:
        user: Target user (CustomUser instance)
        activity: Related Activity instance (optional)
        title: Notification title (required if activity not provided)
        body: Notification body/message (required if activity not provided)
        notification_type: Type of notification ('activity', 'message', 'follow', 'comment', etc.)
        send_push: Whether to send push notification
    
    Returns:
        Notification instance
    """
    try:
        # Default to activity title/body if not provided
        if title is None and activity:
            title = f"New {activity.activity_type}"
        if body is None and activity:
            body = f"{activity.actor.name or activity.actor.username} {activity.activity_type}"

        # Create notification
        notification = Notification.objects.create(
            user=user,
            activity=activity,
            notification_type=notification_type,
            title=title or "New Notification",
            body=body or "You have a new notification",
            is_read=False,
            is_deleted=False
        )

        # Send push notification if enabled
        if send_push:
            try:
                push_result = send_push_notification(
                    user=user,
                    title=notification.title,
                    body=notification.body,
                    data={
                        "notification_id": str(notification.id),
                        "type": notification_type,
                        "activity_id": str(activity.id) if activity else None
                    }
                )
                logger.info(f"Push notification result: {push_result}")
            except Exception as e:
                logger.error(f"Error sending push notification: {str(e)}")
                # Don't fail notification creation if push fails

        return notification

    except Exception as e:
        logger.error(f"Error creating notification: {str(e)}")
        raise


def create_follow_notification(follower, following_user):
    """Create notification when someone follows a user"""
    title = f"{follower.name or follower.username} followed you"
    body = "Check out their profile"


    activity = Activity.objects.create(
        actor=follower,
        receiver=following_user,
        type='follow',
        content=f"Started following you"
    )

    return create_notification(
        user=following_user,
        activity=activity,
        title=title,
        body=body,
        notification_type='follow',
        send_push=True
    )


def create_comment_notification(commenter, poll, original_actor):
    """Create notification when someone comments on a poll"""
    activity = Activity.objects.create(
        actor=commenter,
        receiver=original_actor,
        type='poll_comment',
        poll=poll,
        content=f"Commented on your poll: {poll.title}"
    )

    title = f"{commenter.name or commenter.username} commented on your poll"
    body = poll.title

    return create_notification(
        user=original_actor,
        activity=activity,
        title=title,
        body=body,
        notification_type='poll_comment',
        send_push=True
    )


def create_reaction_notification(reactor, poll, original_actor):
    """Create notification when someone reacts to a poll"""
    activity = Activity.objects.create(
        actor=reactor,
        receiver=original_actor,
        type='poll_react',
        poll=poll,
        content=f"Reacted to your poll: {poll.title}"
    )

    title = f"{reactor.name or reactor.username} reacted to your poll"
    body = poll.title

    return create_notification(
        user=original_actor,
        activity=activity,
        title=title,
        body=body,
        notification_type='poll_react',
        send_push=True
    )


def create_vote_notification(voter, poll, original_actor):
    """Create notification when someone votes on a poll"""
    activity = Activity.objects.create(
        actor=voter,
        receiver=original_actor,
        type='poll_vote',
        poll=poll,
        content=f"Voted on your poll: {poll.title}"
    )

    title = f"{voter.name or voter.username} voted on your poll"
    body = poll.title

    return create_notification(
        user=original_actor,
        activity=activity,
        title=title,
        body=body,
        notification_type='poll_vote',
        send_push=True
    )


def create_message_notification(sender, receiver):
    """Create notification when someone sends a message"""
    title = f"Message from {sender.name or sender.username}"
    body = "You have a new message"

    return create_notification(
        user=receiver,
        title=title,
        body=body,
        notification_type='message',
        send_push=True
    )


def create_report_notification(reporter, poll, reason):
    """Create notification when someone reports a poll"""
    activity = Activity.objects.create(
        actor=reporter,
        receiver=poll.user,
        type='poll_report',
        poll=poll,
        content=f"Report: {reason}"
    )

    title = f"{reporter.name or reporter.username} reported your poll"
    body = f"Reason: {reason[:100]}"

    return create_notification(
        user=poll.user,
        activity=activity,
        title=title,
        body=body,
        notification_type='poll_report',
        send_push=True
    )


def create_message_request_notification(sender, receiver, chat_room=None):
    """Create notification when someone sends a message request"""
    activity = Activity.objects.create(
        actor=sender,
        receiver=receiver,
        type='message_request',
        chat_room=chat_room,
        content=f"Sent you a message request"
    )

    title = f"{sender.name or sender.username} sent you a message request"
    body = "Tap to respond"

    return create_notification(
        user=receiver,
        activity=activity,
        title=title,
        body=body,
        notification_type='message_request',
        send_push=True
    )


def tag_rejection_notification(actor, receiver, poll):
    """Create notification when a tag is rejected"""
    activity = Activity.objects.create(
        actor=actor,
        receiver=receiver,
        type='mention',
        poll=poll,
        content=f"Your tag in {poll.title} was rejected"
    )

    title = f"Tag Rejected in {poll.title}"
    body = f"{actor.name or actor.username} rejected your tag in their poll"

    return create_notification(
        user=receiver,
        activity=activity,
        title=title,
        body=body,
        notification_type='mention',
        send_push=True
    )



{
    "follow": create_follow_notification,
    "poll_comment": create_comment_notification,
}



def can_view_private_content(viewer, target_id):
    """
    Polls and follower lists of a private account are visible to the owner and
    to accepted followers only; public accounts are visible to everyone.
    """
    from accounts.models import CustomUser
    from social.models import UserRelationship
    target = CustomUser.objects.filter(id=target_id).only('id', 'is_private').first()
    if not target:
        return False
    if not target.is_private:
        return True
    if not viewer or not viewer.is_authenticated:
        return False
    if viewer.id == target.id:
        return True
    return UserRelationship.objects.filter(sender=viewer, receiver=target, type='follow', status='active').exists()
