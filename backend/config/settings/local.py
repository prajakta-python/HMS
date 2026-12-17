"""Settings for local development on your laptop."""

# Import every setting from base.py, then override only what differs locally.
from .base import *  # noqa: F403

DEBUG = True

ALLOWED_HOSTS = ['localhost', '127.0.0.1']
