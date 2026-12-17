from django.urls import re_path
from . import consumers

websocket_urlpatterns = [
    re_path(r'ws/chats/$', consumers.ChatListConsumer.as_asgi()),
    re_path(r'ws/chats/(?P<chat_room_id>[\w-]+)/$', consumers.ChatConsumer.as_asgi()),
    re_path(r'ws/message-requests/$', consumers.MessageRequestConsumer.as_asgi()),
]
