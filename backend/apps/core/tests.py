from unittest.mock import patch

import pytest
from django.db import DatabaseError
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient


# A fixture prepares something a test needs. pytest passes it to every test
# that has a parameter with the same name ("api_client").
@pytest.fixture
def api_client():
    # Calls our API inside the test process; no running server needed.
    return APIClient()


@pytest.fixture
def health_url():
    return reverse("core:health-check")


# pytest-django blocks database access by default; this marker allows it for one test.
@pytest.mark.django_db
def test_health_check_returns_ok_when_database_is_reachable(api_client, health_url):
    response = api_client.get(health_url)

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"status": "ok", "database": "ok"}


@pytest.mark.django_db
def test_health_check_does_not_require_login(api_client, health_url):
    # No credentials are sent. AllowAny must override the default IsAuthenticated.
    response = api_client.get(health_url)

    assert response.status_code not in (
        status.HTTP_401_UNAUTHORIZED,
        status.HTTP_403_FORBIDDEN,
    )


def test_health_check_rejects_post(api_client, health_url):
    response = api_client.post(health_url)

    assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED


def test_health_check_returns_503_when_database_is_unavailable(api_client, health_url):
    # Replace `connection` inside views.py with a fake object, only within this block.
    # Its cursor() raises DatabaseError, as if PostgreSQL were down.
    with patch("apps.core.views.connection") as fake_connection:
        fake_connection.cursor.side_effect = DatabaseError
        response = api_client.get(health_url)

    assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
    assert response.json() == {"status": "error", "database": "unavailable"}
