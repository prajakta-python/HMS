from django.urls import path

from . import views

# Namespace: lets other code refer to these URLs as 'core:health-check'
app_name = "core"

urlpatterns = [
    path("health/", views.health_check, name="health-check"),
]
