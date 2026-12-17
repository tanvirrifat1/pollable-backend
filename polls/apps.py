from django.apps import AppConfig


class PollsConfig(AppConfig):
    name = 'polls'
    
    def ready(self):
        """Import signals when app is ready"""
        import polls.signals
