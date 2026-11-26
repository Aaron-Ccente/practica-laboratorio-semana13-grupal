from rest_framework.permissions import BasePermission, SAFE_METHODS


class EsOwnerOAdmin(BasePermission):
    """Solo el propietario del recurso o un administrador puede verlo/modificarlo."""

    def has_object_permission(self, request, view, obj):
        usuario = getattr(obj, "usuario", None) or getattr(obj, "user", None)
        if request.user and (request.user.is_superuser or request.user.is_staff):
            return True
        return bool(usuario and request.user and usuario.pk == request.user.pk)


class EsOwnerOrReadOnly(EsOwnerOAdmin):
    """Lectura pública; escritura únicamente por el propietario o administrador."""

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        return super().has_object_permission(request, view, obj)
