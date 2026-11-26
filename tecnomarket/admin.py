from django.contrib import admin

from .models import (
    CategoriaProducto, Carrito, Cupon, ImagenProducto, ItemCarrito, ItemOrden,
    Orden, Producto, Resena, Vendedor,
)


@admin.register(CategoriaProducto)
class CategoriaProductoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "slug")
    prepopulated_fields = {"slug": ("nombre",)}


@admin.register(Vendedor)
class VendedorAdmin(admin.ModelAdmin):
    list_display = ("nombre_tienda", "usuario", "ruc")


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ("sku", "nombre", "marca", "precio", "stock", "vendedor")
    list_filter = ("categoria", "marca")
    search_fields = ("sku", "nombre", "marca")


@admin.register(Orden)
class OrdenAdmin(admin.ModelAdmin):
    list_display = ("id", "usuario", "estado", "total", "numero_seguimiento")
    list_filter = ("estado", "metodo_pago")


@admin.register(Resena)
class ResenaAdmin(admin.ModelAdmin):
    list_display = ("producto", "usuario", "calificacion", "titulo")
    list_filter = ("calificacion",)


admin.site.register(ImagenProducto)
admin.site.register(Cupon)
admin.site.register(Carrito)
admin.site.register(ItemCarrito)
admin.site.register(ItemOrden)
