from rest_framework.permissions import BasePermission

from accounts.models import Usuario
from .models import Orden


class EsVendedorOAdmin(BasePermission):
    """Gestión de productos y estados de orden: vendedor o administrador."""

    mensaje = "Se requiere rol de vendedor o administrador."

    def has_permission(self, request, view):
        usuario = request.user
        return bool(usuario and usuario.is_authenticated and usuario.es_vendedor)


class EsVendedorDelProductoOAdmin(BasePermission):
    """Un vendedor solo modifica sus propios productos / órdenes."""

    def has_object_permission(self, request, view, obj):
        usuario = request.user
        if not usuario or not usuario.is_authenticated:
            return False
        if usuario.es_personal_biblioteca:
            return True
        if isinstance(obj, Orden):
            return all(
                item.producto and item.producto.vendedor_id
                and getattr(usuario, "vendedor", None)
                and item.producto.vendedor_id == usuario.vendedor.pk
                for item in obj.items.all()
            )
        vendedor = getattr(obj, "vendedor", None)
        return bool(
            vendedor and getattr(usuario, "vendedor", None)
            and vendedor.pk == usuario.vendedor.pk
        )


class EsCompradorVerificado(BasePermission):
    """RF4: solo puede reseñar un producto que haya comprado."""

    mensaje = "Solo puede reseñar productos que haya comprado."

    def has_permission(self, request, view):
        usuario = request.user
        if not usuario or not usuario.is_authenticated:
            return False
        producto_id = request.data.get("producto_id") or request.data.get("producto")
        if not producto_id:
            return False
        return Orden.objects.filter(
            usuario=usuario, items__producto_id=producto_id
        ).exclude(estado="cancelada").exists()


class PuedeVender(EsVendedorOAdmin):
    """Alias explícito del permiso personalizado PuedeVender (RF5)."""
