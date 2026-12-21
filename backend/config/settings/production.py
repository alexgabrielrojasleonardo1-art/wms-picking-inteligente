"""Configuracion endurecida para despliegue en produccion."""

import os

from .base import *  # noqa: F401, F403

DEBUG = False
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "True").lower() == "true"
CSRF_COOKIE_SECURE = os.environ.get("CSRF_COOKIE_SECURE", "True").lower() == "true"
JWT_REFRESH_COOKIE_SECURE = os.environ.get("JWT_REFRESH_COOKIE_SECURE", "True").lower() == "true"
SECURE_CONTENT_TYPE_NOSNIFF = True
