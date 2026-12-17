"""Settings for the production server. DEBUG stays False (from base.py)."""

from .base import *  # noqa: F403
from .base import env

# Domains this server answers to, e.g. "api.example.com". Requests for any other host are rejected.
ALLOWED_HOSTS = env.list('DJANGO_ALLOWED_HOSTS')


# --- HTTPS and security headers ---
# On AWS, a load balancer handles HTTPS and forwards plain HTTP to Django.
# This header tells Django the original request was HTTPS.
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_SSL_REDIRECT = env.bool('DJANGO_SECURE_SSL_REDIRECT', default=True)

# Send cookies only over HTTPS.
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

# HSTS: browsers remember to use HTTPS only. Start small; raise to 31536000 (1 year)
# once HTTPS is confirmed working, because browsers cache this rule.
SECURE_HSTS_SECONDS = env.int('DJANGO_SECURE_HSTS_SECONDS', default=60)
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = env.bool('DJANGO_SECURE_HSTS_PRELOAD', default=False)
