from django.db import DatabaseError, connection
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .serializers import HealthCheckSerializer


# Swagger documentation for this endpoint. Changes nothing about how the view runs.
@extend_schema(
    summary="API health check",
    description="Checks that the API is running and can reach the database. "
    "Used by load balancers and monitoring.",
    responses={200: HealthCheckSerializer, 503: HealthCheckSerializer},
    auth=[],  # shows in Swagger that no login is needed
    tags=["Health"],
)
# @api_view turns a plain function into a DRF view: it accepts only the listed
# HTTP methods (others get 405) and returns JSON through Response.
@api_view(["GET"])
# Overrides the default IsAuthenticated: load balancers call this without logging in.
@permission_classes([AllowAny])
def health_check(request):
    """Report whether the API is running and can reach the database."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        # 503 tells the load balancer "do not send traffic to this server right now".
        return Response(
            {"status": "error", "database": "unavailable"},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    return Response({"status": "ok", "database": "ok"})
