from django.urls import re_path
from . import consumers
from .count_consumer import CountConsumer


websocket_urlpatterns = [
    re_path(r'ws/notifications/$', consumers.NotificationConsumer.as_asgi()),
    re_path(r'ws/counts/$', CountConsumer.as_asgi()),
]

