from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    # Full Python path, because the app lives inside the apps/ package
    name = "apps.core"
