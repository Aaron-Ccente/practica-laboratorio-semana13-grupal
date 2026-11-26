import logging

from rest_framework.views import exception_handler

logger = logging.getLogger("seguridad.api")


def handler_con_registro(exc, context):
    """Registra las excepciones de la API y conserva el formato DRF."""
    response = exception_handler(exc, context)
    if response is not None and response.status_code >= 400:
        request = context.get("request")
        vista = context.get("view")
        logger.warning(
            "%s %s -> %s | %s",
            getattr(request, "method", "?"),
            getattr(request, "path", "?"),
            response.status_code,
            type(vista).__name__ if vista else "?",
        )
    return response
