
import os

from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'votely_backend.settings')

django_asgi_app = get_asgi_application()

# Import routing modules after Django initialization
from polls.routing import websocket_urlpatterns as polls_ws
from chats.routing import websocket_urlpatterns as chats_ws
from social.routing import websocket_urlpatterns as social_ws

# Combine all WebSocket URL patterns
all_ws_patterns = []
all_ws_patterns.extend(polls_ws)
all_ws_patterns.extend(chats_ws)
all_ws_patterns.extend(social_ws)

application = ProtocolTypeRouter({
    "http": django_asgi_app,
    "websocket": AuthMiddlewareStack(
        URLRouter(all_ws_patterns)
    ),
})

