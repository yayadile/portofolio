from django.apps import AppConfig


class PortfolioConfig(AppConfig):
    name = 'portfolio'

    def ready(self):
        # Daftarkan sinyal invalidasi cache.
        from . import signals  # noqa: F401
