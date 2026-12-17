import json

from rest_framework import  status
from rest_framework.decorators import APIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from django.shortcuts import get_object_or_404
from django.db.models import Q

from social.firebase import send_bulk_push_notification, send_push_notification
from social.utils import create_notification
from votely_backend.api.response import ApiResponse
from .models import UserRelationship, Activity, Notification, DeviceToken
from .serializers import MyActivitySerializer, UserRelationshipSerializer, ActivitySerializer, NotificationSerializer, DeviceTokenSerializer
from accounts.models import CustomUser
from django.conf import settings

class FollowUserView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, user_id):
        """Follow a user"""
        if user_id == self.request.user.id:
            return ApiResponse.error(
                message="You cannot follow yourself",
                status_code=status.HTTP_400_BAD_REQUEST
            )

        target_user = get_object_or_404(CustomUser, id=user_id)

        if target_user == request.user:
            return ApiResponse.error(
                message="You cannot follow yourself",
                status_code=status.HTTP_400_BAD_REQUEST
            )

        # Check if already following
        existing = UserRelationship.objects.filter(
            sender=request.user,
            receiver=target_user,
            type='follow'
        ).first()

        if existing and existing.status == 'active':
            return ApiResponse.error(
                message="Already following this user",
                status_code=status.HTTP_400_BAD_REQUEST
            )
        elif existing and existing.status == 'pending':
            return ApiResponse.error(
                message="Follow request already sent to this user",
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        if target_user.is_private:
            follow_request = UserRelationship.objects.create(
                sender=request.user,
                receiver=target_user,
                type='follow',
                status='pending'
            )
            body = json.dumps({
                "relationship_id": follow_request.id,
                "sender_id": request.user.id,
                "sender_username": request.user.username,
                "sender_name": request.user.name,
                "message": f"{request.user.name or request.user.username} has requested to follow you."
            })
            create_notification(
                target_user,
                title="Follow Request",
                body=body,
                notification_type='follow_request',
                send_push=True
            )

            return ApiResponse.error(
                message="This user has a private account. Follow request sent.",
                status_code=status.HTTP_202_ACCEPTED
            )

        # Check if blocked by this user
        if UserRelationship.objects.filter(
            sender=target_user,
            receiver=request.user,
            type='block'
        ).exists():
            return ApiResponse.error(
                message="You are blocked by this user",
                status_code=status.HTTP_403_FORBIDDEN
            )

        follow_relationship = UserRelationship.objects.create(
            sender=request.user,
            receiver=target_user,
            type='follow',
            status='active'
        )

        serializer = UserRelationshipSerializer(follow_relationship)

        return ApiResponse.success(
            data=serializer.data,
            message="User followed successfully",
            status_code=status.HTTP_201_CREATED
        )


class UnfollowUserView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, user_id):
        """Unfollow a user"""
        if user_id == self.request.user.id:
            return ApiResponse.error(
                message="You cannot unfollow yourself",
                status_code=status.HTTP_400_BAD_REQUEST
            )

        target_user = get_object_or_404(CustomUser, id=user_id)

        follow_relationship = get_object_or_404(
            UserRelationship,
            sender=request.user,
            receiver=target_user,
            type='follow'
        )

        follow_relationship.delete()

        return ApiResponse.success(
            message="User unfollowed successfully",
            status_code=status.HTTP_204_NO_CONTENT
        )


class FollowBackView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, user_id):
        """Follow back a user who is following you"""
        target_user = get_object_or_404(CustomUser, id=user_id)

        if user_id == self.request.user.id:
            return ApiResponse.error(
                message="You cannot follow yourself",
                status_code=status.HTTP_400_BAD_REQUEST
            )

        # Check if they are following us
        if not UserRelationship.objects.filter(
            sender=target_user,
            receiver=request.user,
            type='follow'
        ).exists():
            return ApiResponse.error(
                message="This user is not following you",
                status_code=status.HTTP_400_BAD_REQUEST
            )

        # Check if already following
        if UserRelationship.objects.filter(
            sender=request.user,
            receiver=target_user,
            type='follow'
        ).exists():
            return ApiResponse.error(
                message="Already following this user",
                status_code=status.HTTP_400_BAD_REQUEST
            )

        follow_relationship = UserRelationship.objects.create(
            sender=request.user,
            receiver=target_user,
            type='follow',
            status='active'
        )

        serializer = UserRelationshipSerializer(follow_relationship)

        return ApiResponse.success(
            data=serializer.data,
            message="Follow back successful",
            status_code=status.HTTP_201_CREATED
        )


class AcceptFollowRequestView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, relationship_id):
        """Accept a follow request"""
    
        relationship = get_object_or_404(UserRelationship, id=relationship_id, receiver=request.user, type='follow', status='pending')

        relationship.status = 'active'
        relationship.save()

        serializer = UserRelationshipSerializer(relationship)

        return ApiResponse.success(
            data=serializer.data,
            message="Follow request accepted",
            status_code=status.HTTP_200_OK
        )


class BlockUserView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, user_id):
        """Block a user"""
        if user_id == self.request.user.id:
            return ApiResponse.error(
                message="You cannot block yourself",
                status_code=status.HTTP_400_BAD_REQUEST
            )

        target_user = get_object_or_404(CustomUser, id=user_id)

        if target_user == request.user:
            return ApiResponse.error(
                message="You cannot block yourself",
                status_code=status.HTTP_400_BAD_REQUEST
            )

        # Check if already blocked
        if UserRelationship.objects.filter(
            sender=request.user,
            receiver=target_user,
            type='block'
        ).exists():
            return ApiResponse.error(
                message="User already blocked",
                status_code=status.HTTP_400_BAD_REQUEST
            )

        # Remove follow relationships
        UserRelationship.objects.filter(
            Q(sender=request.user, receiver=target_user, type='follow') |
            Q(sender=target_user, receiver=request.user, type='follow')
        ).delete()

        block_relationship = UserRelationship.objects.create(
            sender=request.user,
            receiver=target_user,
            type='block',
            status='active'
        )

        serializer = UserRelationshipSerializer(block_relationship)

        return ApiResponse.success(
            data=serializer.data,
            message="User blocked successfully",
            status_code=status.HTTP_201_CREATED
        )


class UnblockUserView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, user_id):
        """Unblock a user"""
        target_user = get_object_or_404(CustomUser, id=user_id)

        block_relationship = get_object_or_404(
            UserRelationship,
            sender=request.user,
            receiver=target_user,
            type='block'
        )

        block_relationship.delete()

        return ApiResponse.success(
            message="User unblocked successfully",
            status_code=status.HTTP_204_NO_CONTENT
        )


class MyFollowingListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Get users I'm following or users followed by a specific user"""
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 10))
        search = request.query_params.get('search', '')
        user_id = request.query_params.get('user_id')

        if user_id:
            from social.utils import can_view_private_content
            # Someone else's list: accepted follows only, hidden for private accounts.
            following = UserRelationship.objects.filter(
                sender_id=user_id,
                type='follow',
                status='active',
            ).select_related('receiver')
            if not can_view_private_content(request.user, user_id):
                following = following.none()
        else:
            following = UserRelationship.objects.filter(
                sender=request.user,
                type='follow'
            ).select_related('receiver')

        if search:
            following = following.filter(receiver__username__icontains=search)

        following = following.order_by('-created_at')

        total_count = following.count()
        start = (page - 1) * page_size
        end = start + page_size

        data = [
            {
                'id': rel.receiver.id,
                'username': rel.receiver.username,
                'name': rel.receiver.name,
                'image': f"{settings.BASE_URL}{rel.receiver.image.url}" if rel.receiver.image else None,
                'followed_at': rel.created_at.isoformat(),
                'follow_request_sent': UserRelationship.objects.filter(
                    sender=request.user,
                    receiver=rel.receiver,
                    type='follow',
                    status='pending'
                ).exists(),
                'is_followed_by_me': UserRelationship.objects.filter(
                    sender=request.user,
                    receiver=rel.receiver,
                    type='follow',
                    status='active'
                ).exists(),
                'is_premium':rel.receiver.is_premium 
            }
            for rel in following[start:end]
        ]

        return ApiResponse.success(
            data={
                'following': data,
                'pagination': {
                    'page': page,
                    'page_size': page_size,
                    'total': total_count,
                    'pages': (total_count + page_size - 1) // page_size
                }
            },
            message="Following list retrieved successfully",
            status_code=status.HTTP_200_OK
        )


class MyFollowersListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Get my followers"""
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 10))
        search = request.query_params.get('search', '')
        user_id = request.query_params.get('user_id')

        if user_id:
            from social.utils import can_view_private_content
            # Someone else's list: accepted follows only, hidden for private accounts.
            followers = UserRelationship.objects.filter(
                receiver_id=user_id,
                type='follow',
                status='active',
            ).select_related('sender')
            if not can_view_private_content(request.user, user_id):
                followers = followers.none()
        else:
            followers = UserRelationship.objects.filter(
                receiver=request.user,
            type='follow'
        ).select_related('sender')

        if search:
            followers = followers.filter(sender__username__icontains=search)

        followers = followers.order_by('-created_at')

        total_count = followers.count()
        start = (page - 1) * page_size
        end = start + page_size

        data = [
            {
                'id': rel.sender.id,
                'username': rel.sender.username,
                'name': rel.sender.name,
                'image': f"{settings.BASE_URL}{rel.sender.image.url}" if rel.sender.image else None,
                'followed_at': rel.created_at.isoformat(),
                'follow_request_sent': UserRelationship.objects.filter(
                    sender=request.user,
                    receiver=rel.sender,
                    type='follow',
                    status='pending'
                ).exists(),
                'is_following_back': UserRelationship.objects.filter(
                    sender=request.user,
                    receiver=rel.sender,
                    type='follow',
                    status='active'
                ).exists(),
                'is_premium':rel.sender.is_premium
            }
            for rel in followers[start:end]
        ]

        return ApiResponse.success(
            data={
                'followers': data,
                'pagination': {
                    'page': page,
                    'page_size': page_size,
                    'total': total_count,
                    'pages': (total_count + page_size - 1) // page_size
                }
            },
            message="Followers list retrieved successfully",
            status_code=status.HTTP_200_OK
        )


class RecentActivityListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Get recent activities for the authenticated user"""
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 20))

        activities = Activity.objects.filter(
            actor=request.user,
            is_deleted=False
        ).select_related('actor')

        total_count = activities.count()
        start = (page - 1) * page_size
        end = start + page_size

        serializer = MyActivitySerializer(activities[start:end], many=True)

        return ApiResponse.success(
            data={
                'activities': serializer.data,
                'pagination': {
                    'page': page,
                    'page_size': page_size,
                    'total': total_count,
                    'pages': (total_count + page_size - 1) // page_size
                }
            },
            message="Activities retrieved successfully",
            status_code=status.HTTP_200_OK
        )


class DeleteActivityView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, activity_id):
        """Delete/hide an activity"""
        activity = get_object_or_404(Activity, id=activity_id)

        if activity.actor != request.user:
            return ApiResponse.error(
                message="You can only delete your own activities",
                status_code=status.HTTP_403_FORBIDDEN
            )

        activity.is_deleted = True
        activity.save()

        return ApiResponse.success(
            message="Activity deleted successfully",
            status_code=status.HTTP_204_NO_CONTENT
        )



class NotificationListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Get notifications for authenticated user"""
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 20))
        unread_only = request.query_params.get('unread_only', 'false').lower() == 'true'

        notifications = Notification.objects.filter(
            user=request.user,
            is_deleted=False
        ).select_related('activity')

        if unread_only:
            notifications = notifications.filter(is_read=False)

        notifications = notifications.order_by('-created_at')

        total_count = notifications.count()
        start = (page - 1) * page_size
        end = start + page_size

        serializer = NotificationSerializer(notifications[start:end], many=True, context={'user': request.user})

        return ApiResponse.success(
            data={
                'notifications': serializer.data,
                'pagination': {
                    'page': page,
                    'page_size': page_size,
                    'total': total_count,
                    'pages': (total_count + page_size - 1) // page_size
                }
            },
            message="Notifications retrieved successfully",
            status_code=status.HTTP_200_OK
        )


class MarkNotificationAsReadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, notification_id):
        """Mark notification as read"""
        notification = get_object_or_404(Notification, id=notification_id, user=request.user)

        notification.is_read = True
        notification.save()

        serializer = NotificationSerializer(notification)

        return ApiResponse.success(
            data=serializer.data,
            message="Notification marked as read",
            status_code=status.HTTP_200_OK
        )


class MarkAllNotificationsAsReadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        """Mark all notifications as read"""
        notifications = Notification.objects.filter(
            user=request.user,
            is_read=False,
            is_deleted=False
        )

        updated_count = notifications.update(is_read=True)

        return ApiResponse.success(
            data={'updated_count': updated_count},
            message="All notifications marked as read",
            status_code=status.HTTP_200_OK
        )


class DeleteNotificationView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, notification_id):
        """Delete a notification"""
        notification = get_object_or_404(Notification, id=notification_id, user=request.user)

        notification.is_deleted = True
        notification.save()

        return ApiResponse.success(
            message="Notification deleted successfully",
            status_code=status.HTTP_204_NO_CONTENT
        )


class DeleteAllNotificationsView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request):
        """Delete all notifications"""
        notifications = Notification.objects.filter(
            user=request.user,
            is_deleted=False
        )

        deleted_count = notifications.update(is_deleted=True)

        return ApiResponse.success(
            data={'deleted_count': deleted_count},
            message="All notifications deleted",
            status_code=status.HTTP_204_NO_CONTENT
        )


class TestPushNotificationView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        """Test push notification by sending a test notification to the user"""

        title = "Test Notification"
        body = "This is a test notification sent from the API."
        title = request.data.get('title', title)
        body = request.data.get('body', body)
        users = CustomUser.objects.filter(device_tokens__is_active=True).distinct()
        for user in users:
            send_push_notification(user, title, body, data=None, sound="default")
        return ApiResponse.success(
            message="Test push notification sent to all users with active device tokens",
            status_code=status.HTTP_200_OK
        )

class DeviceTokenRegisterView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        """Register a device token for push notifications"""
        token = request.data.get('token')
        device_type = request.data.get('device_type', 'android')
        device_name = request.data.get('device_name', '')

        if not token:
            return ApiResponse.error(
                message="Token is required",
                status_code=status.HTTP_400_BAD_REQUEST
            )

        device_token, created = DeviceToken.objects.update_or_create(
            user=request.user,
            token=token,
            defaults={
                'device_type': device_type,
                'device_name': device_name,
                'is_active': True
            }
        )

        serializer = DeviceTokenSerializer(device_token)

        message = "Device token registered" if created else "Device token updated"
        status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK

        return ApiResponse.success(
            data=serializer.data,
            message=message,
            status_code=status_code
        )


class DeviceTokenUnregisterView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        """Unregister a device token"""
        token = request.data.get('token')

        if not token:
            return ApiResponse.error(
                message="Token is required",
                status_code=status.HTTP_400_BAD_REQUEST
            )

        device_token = get_object_or_404(
            DeviceToken,
            user=request.user,
            token=token
        )

        device_token.delete()

        return ApiResponse.success(
            message="Device token unregistered successfully",
            status_code=status.HTTP_204_NO_CONTENT
        )


class UnreadNotificationCountView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Get count of unread notifications"""
        unread_count = Notification.objects.filter(
            user=request.user,
            is_read=False,
            is_deleted=False
        ).count()

        return ApiResponse.success(
            data={'unread_count': unread_count},
            message="Unread notification count retrieved",
            status_code=status.HTTP_200_OK
        )


class CountView(APIView):
    """Get all counts: notifications and messages"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Get notification and message counts"""
        from chats.models import Message, ChatRoom

        # Unread notifications count
        unread_notifications = Notification.objects.filter(
            user=request.user,
            is_read=False,
            is_deleted=False
        ).count()
        
        # Total notifications count
        total_notifications = Notification.objects.filter(
            user=request.user,
            is_deleted=False
        ).count()
        
        # Unread messages count and unread chat rooms
        user_chat_rooms = ChatRoom.objects.filter(
            members__user=request.user
        ).distinct()
        
        unread_messages = Message.objects.filter(
            chat_room__in=user_chat_rooms,
            is_deleted=False,
            is_read=False
        ).exclude(sender=request.user).count()
        
        # Get unread count per chat room
        unread_chats = []
        for room in user_chat_rooms:
            unread_count = Message.objects.filter(
                chat_room=room,
                is_deleted=False,
                is_read=False
            ).exclude(sender=request.user).count()
            
            if unread_count > 0:
                unread_chats.append({
                    "room_id": room.id,
                    "unread_count": unread_count
                })
        
        return ApiResponse.success(
            data={
                "notifications": {
                    "unread": unread_notifications,
                    "total": total_notifications
                },
                "messages": {
                    "unread": unread_messages,
                    "unread_chats": unread_chats
                }
            },
            message="Counts retrieved successfully",
            status_code=status.HTTP_200_OK
        )


