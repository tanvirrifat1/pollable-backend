from django.urls import path
from .views import (
    BlockUserListView, ChatListView, DeleteChatView, MessageListView, SendMessageView,
    MessageRequestListView, AcceptMessageRequestView,
    RejectMessageRequestView, DeleteMessageRequestView,
    BlockUserView, UnblockUserView, SearchMessageView
)

urlpatterns = [
    # Chat operations
    path('', ChatListView.as_view(), name='chat-list'),
    path('<str:chat_room_id>/messages/', MessageListView.as_view(), name='message-list'),
    path('<str:chat_room_id>/send/', SendMessageView.as_view(), name='send-message'),
    path('<int:chat_room_id>/delete/', DeleteChatView.as_view(), name='delete-chat'),
    
    # Message requests
    path('requests/', MessageRequestListView.as_view(), name='message-requests'),
    path('requests/<int:request_id>/accept/', AcceptMessageRequestView.as_view(), name='accept-request'),
    path('requests/<int:request_id>/reject/', RejectMessageRequestView.as_view(), name='reject-request'),
    path('requests/<int:request_id>/delete/', DeleteMessageRequestView.as_view(), name='delete-request'),
    
    # Block/Unblock
    path('block/list/', BlockUserListView.as_view(), name='block-user-list'),
    path('block/<int:user_id>/', BlockUserView.as_view(), name='block-user'),
    path('unblock/<int:user_id>/', UnblockUserView.as_view(), name='unblock-user'),
    
    # Search
    path('search/', SearchMessageView.as_view(), name='search-message'),
]



