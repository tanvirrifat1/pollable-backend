from django.urls import path
from .views import (
    AcceptFollowRequestView,
    FollowUserView,
    TestPushNotificationView,
    UnfollowUserView,
    FollowBackView,
    BlockUserView,
    UnblockUserView,
    MyFollowingListView,
    MyFollowersListView,
    RecentActivityListView,
    DeleteActivityView,
    NotificationListView,
    MarkNotificationAsReadView,
    MarkAllNotificationsAsReadView,
    DeleteNotificationView,
    DeleteAllNotificationsView,
    DeviceTokenRegisterView,
    DeviceTokenUnregisterView,
    UnreadNotificationCountView,
    CountView,
)

urlpatterns = [
    # Follow/Unfollow
    path('follow/<str:user_id>/', FollowUserView.as_view(), name='follow-user'),
    path('unfollow/<str:user_id>/', UnfollowUserView.as_view(), name='unfollow-user'),
    path('follow-back/<str:user_id>/', FollowBackView.as_view(), name='follow-back'),
    path('follow-request-accept/<str:relationship_id>/', AcceptFollowRequestView.as_view(), name='follow-request-accept'),  # Accept a follow request
    
    # Block/Unblock
    path('block/<str:user_id>/', BlockUserView.as_view(), name='block-user'),
    path('unblock/<str:user_id>/', UnblockUserView.as_view(), name='unblock-user'),

    # Following/Followers Lists
    path('following/', MyFollowingListView.as_view(), name='my-following'),
    path('followers/', MyFollowersListView.as_view(), name='my-followers'),

    # Activities
    path('activities/', RecentActivityListView.as_view(), name='activities-list'),
    path('activities/<str:activity_id>/delete/', DeleteActivityView.as_view(), name='delete-activity'),

    # Notifications
    path('notifications/', NotificationListView.as_view(), name='notifications-list'),
    path('notifications/<str:notification_id>/read/', MarkNotificationAsReadView.as_view(), name='mark-notification-read'),
    path('notifications/mark-all-read/', MarkAllNotificationsAsReadView.as_view(), name='mark-all-notifications-read'),
    path('notifications/<str:notification_id>/delete/', DeleteNotificationView.as_view(), name='delete-notification'),
    path('notifications/delete-all/', DeleteAllNotificationsView.as_view(), name='delete-all-notifications'),
    path('notifications/unread-count/', UnreadNotificationCountView.as_view(), name='unread-notification-count'),
    path('notifications/test-push/', TestPushNotificationView.as_view(), name='test-push-notification'),

    # Counts
    path('counts/', CountView.as_view(), name='counts'),

    # Device Token
    path('device-token/register/', DeviceTokenRegisterView.as_view(), name='register-device-token'),
    path('device-token/unregister/', DeviceTokenUnregisterView.as_view(), name='unregister-device-token'),
]