"""Settings for automated tests (pytest). DEBUG stays False (from base.py), like production."""

from .base import *  # noqa: F403

# Real password hashing is slow on purpose (to make cracking hard).
# Tests do not need that protection, and a fast hasher keeps them quick.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
