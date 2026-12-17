from rest_framework import serializers


class HealthCheckSerializer(serializers.Serializer):
    """Shape of the health-check response. Used only to document it in Swagger."""

    status = serializers.CharField(help_text='"ok" or "error"')
    database = serializers.CharField(help_text='"ok" or "unavailable"')
