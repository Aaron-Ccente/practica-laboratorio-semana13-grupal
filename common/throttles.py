"""Limitadores de velocidad con registro de auditoría para monitoreo."""
import logging

from rest_framework.throttling import SimpleRateThrottle

logger = logging.getLogger("seguridad.throttles")


class ThrottleConRegistro(SimpleRateThrottle):
    """Clave de caché por usuario o IP según el ámbito del limitador."""

    def get_cache_key(self, request, view):
        usuario = getattr(request, "user", None)
        autenticado = bool(usuario and usuario.is_authenticated)
        if self.scope in ("anon", "anon_ecommerce") and autenticado:
            return None  # los usuarios autenticados usan su propio scope
        if self.scope in ("user", "user_ecommerce") and not autenticado:
            return None  # los anónimos usan el scope anon
        ident = usuario.pk if autenticado else self.get_ident(request)
        return self.cache_format % {"scope": self.scope, "ident": ident}

    def allow_request(self, request, view):
        permitido = super().allow_request(request, view)
        if not permitido:
            usuario = getattr(request, "user", None)
            identidad = getattr(usuario, "username", "anónimo") if usuario else "anónimo"
            logger.warning(
                "THROTTLE scope=%s metodo=%s ruta=%s usuario=%s ip=%s",
                self.scope,
                request.method,
                request.path,
                identidad,
                self.get_ident(request),
            )
        return permitido


class AnonCatalogoThrottle(ThrottleConRegistro):
    scope = "anon"


class AnonEcommerceThrottle(ThrottleConRegistro):
    scope = "anon_ecommerce"


class UsuarioApiThrottle(ThrottleConRegistro):
    scope = "user"


class UsuarioEcommerceThrottle(ThrottleConRegistro):
    scope = "user_ecommerce"


class BurstThrottle(ThrottleConRegistro):
    scope = "burst"


class CheckoutThrottle(ThrottleConRegistro):
    scope = "checkout"


class SearchThrottle(ThrottleConRegistro):
    scope = "search"
