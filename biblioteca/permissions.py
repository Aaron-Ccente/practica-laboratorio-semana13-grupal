from rest_framework.permissions import BasePermission

MAX_PRESTAMOS_ACTIVOS = 5


class EsBibliotecarioOAdmin(BasePermission):
    """CRUD de catálogo y gestión de préstamos: bibliotecario o administrador."""

    mensaje = "Se requiere rol de bibliotecario o administrador."

    def has_permission(self, request, view):
        usuario = request.user
        return bool(
            usuario
            and usuario.is_authenticated
            and (usuario.es_personal_biblioteca)
        )


class PuedeCrearPrestamo(EsBibliotecarioOAdmin):
    """RF2/RF4: además del rol, verifica el límite de 5 préstamos activos."""

    mensaje = "El usuario ya tiene 5 préstamos activos (límite máximo)."

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        from .models import Prestamo

        usuario_id = request.data.get("usuario_id") or request.data.get("usuario")
        if not usuario_id and request.user.is_authenticated:
            usuario_id = request.user.pk
        if not usuario_id:
            return False
        activos = Prestamo.objects.filter(usuario_id=usuario_id, estado="activo").count()
        return activos < MAX_PRESTAMOS_ACTIVOS
