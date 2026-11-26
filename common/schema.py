"""Extensiones de drf-spectacular para la autenticación personalizada."""
from django.conf import settings
from drf_spectacular.extensions import OpenApiAuthenticationExtension


class SesionApiScheme(OpenApiAuthenticationExtension):
    target_class = "common.authentication.CsrfExemptSessionAuthentication"
    name = "cookieAuth"

    def get_security_definition(self, auto_schema):
        return {
            "type": "apiKey",
            "in": "cookie",
            "name": settings.SESSION_COOKIE_NAME,
            "description": "Sesión del admin web (CSRF exento solo en la API).",
        }
