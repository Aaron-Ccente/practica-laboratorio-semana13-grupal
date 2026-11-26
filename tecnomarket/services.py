"""Lógica de negocio reutilizable: totales, checkout y cambio de estado."""
from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP

from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from .models import Carrito, Cupon, ItemOrden, Orden, Producto

IGV = Decimal("0.18")


def _redondear(valor):
    return valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def obtener_carrito(usuario):
    """Garantiza como máximo un carrito activo por usuario."""
    carrito, _creado = Carrito.objects.get_or_create(usuario=usuario, activo=True)
    return carrito


def calcular_totales(items, cupon=None):
    """Totales del carrito: IGV 18% y descuento opcional por cupón."""
    subtotal = sum(
        (item.producto.precio_con_descuento * item.cantidad for item in items),
        Decimal("0.00"),
    )
    impuestos = _redondear(subtotal * IGV)
    total = subtotal + impuestos
    descuento = Decimal("0.00")
    if cupon and cupon.activo:
        descuento = _redondear(subtotal * cupon.porcentaje_descuento / Decimal(100))
    base_descontada = subtotal - descuento
    impuestos_descontados = _redondear(base_descontada * IGV)
    return {
        "subtotal": _redondear(subtotal),
        "impuestos": impuestos,
        "total": _redondear(total),
        "descuento": descuento,
        "total_con_descuento": _redondear(base_descontada + impuestos_descontados),
        "cantidad_items": sum(item.cantidad for item in items),
    }


def resolver_cupon(codigo):
    if not codigo:
        return None
    try:
        return Cupon.objects.get(codigo__iexact=codigo, activo=True)
    except Cupon.DoesNotExist:
        raise serializers.ValidationError({"cupon_codigo": "El cupón no existe o no está activo."})


@transaction.atomic
def checkout(carrito, direccion_envio, metodo_pago, codigo_cupon=None):
    """Convierte un carrito activo en orden con snapshots de precios."""
    items = list(carrito.items.select_related("producto"))
    if not items:
        raise serializers.ValidationError({"carrito": "El carrito está vacío."})

    productos = list(
        Producto.objects.select_for_update().filter(
            pk__in=[item.producto_id for item in items]
        )
    )
    precios = {producto.pk: producto for producto in productos}
    for item in items:
        producto = precios[item.producto_id]
        if item.cantidad > producto.stock:
            raise serializers.ValidationError({
                "cantidad": f"Stock insuficiente para {producto.nombre} "
                            f"(disponible: {producto.stock})."
            })

    cupon = resolver_cupon(codigo_cupon)
    totales = calcular_totales(items, cupon)

    orden = Orden.objects.create(
        usuario=carrito.usuario,
        direccion_envio=direccion_envio,
        metodo_pago=metodo_pago,
        total=totales["total_con_descuento"],
    )
    for item in items:
        producto = precios[item.producto_id]
        ItemOrden.objects.create(
            orden=orden,
            producto=producto,
            sku=producto.sku,
            nombre=producto.nombre,
            precio_unitario=producto.precio_con_descuento,
            cantidad=item.cantidad,
        )
        producto.stock -= item.cantidad
        producto.save(update_fields=["stock"])

    carrito.cupon = cupon
    carrito.activo = False
    carrito.save(update_fields=["cupon", "activo"])
    return orden


@transaction.atomic
def aplicar_estado(orden, estado):
    """Aplica el flujo de estados y genera el número de seguimiento."""
    permitidas = [valor for valor, _etiqueta in Orden.ESTADOS]
    if estado not in permitidas:
        raise serializers.ValidationError({"estado": "Estado no válido."})
    if orden.estado == "cancelada":
        raise serializers.ValidationError({"estado": "La orden está cancelada y no puede cambiar."})
    if estado == "enviada" and not orden.numero_seguimiento:
        orden.numero_seguimiento = f"TM-{timezone.now():%Y%m%d}-{orden.pk:05d}"
    orden.estado = estado
    orden.save(update_fields=["estado", "numero_seguimiento", "fecha_actualizacion"])
    return orden


@transaction.atomic
def cancelar_orden(orden):
    """Cancela una orden pendiente y devuelve el stock."""
    if orden.estado != "pendiente":
        raise serializers.ValidationError(
            {"estado": "Solo se pueden cancelar órdenes pendientes."}
        )
    for item in orden.items.select_related("producto"):
        if item.producto:
            item.producto.stock += item.cantidad
            item.producto.save(update_fields=["stock"])
    orden.estado = "cancelada"
    orden.save(update_fields=["estado", "fecha_actualizacion"])
    return orden


def tiempo_estimado_entrega(orden):
    """Entre 3 y 5 días después de la creación (se usa el extremo superior)."""
    return (orden.fecha_creacion + timedelta(days=5)).date()
