from django.apps import AppConfig


class ChatsConfig(AppConfig):
    name = 'chats'
    
    def ready(self):
        """Import signals when Django starts"""
        import chats.signal
