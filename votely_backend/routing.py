from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
from django.urls import path
from polls.routing import websocket_urlpatterns as polls_ws
from social.routing import websocket_urlpatterns as social_ws
from chats.routing import websocket_urlpatterns as chats_ws

# Combine all WebSocket URL patterns
all_ws_urls = polls_ws + social_ws + chats_ws

application = ProtocolTypeRouter({
    "websocket": AuthMiddlewareStack(
        URLRouter(
            all_ws_urls
        )
    ),
})
