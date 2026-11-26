"""Serializadores avanzados del Caso 2 (RF1 a RF4)."""
from django.db.models import Avg
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from accounts.serializers import UsuarioResumenSerializer
from .models import (
    CategoriaProducto, Carrito, Cupon, ImagenProducto, ItemCarrito, ItemOrden,
    Orden, Producto, Resena, Vendedor,
)
from .services import calcular_totales, resolver_cupon, tiempo_estimado_entrega


class CategoriaProductoSerializer(serializers.ModelSerializer):
    class Meta:
        model = CategoriaProducto
        fields = ["id", "nombre", "slug", "descripcion", "imagen"]


class VendedorSerializer(serializers.ModelSerializer):
    url = serializers.HyperlinkedIdentityField(view_name="vendedor-detail")
    usuario = UsuarioResumenSerializer(read_only=True)

    class Meta:
        model = Vendedor
        fields = ["id", "url", "usuario", "nombre_tienda", "ruc"]


class ImagenProductoSerializer(serializers.ModelSerializer):
    class Meta:
        model = ImagenProducto
        fields = ["id", "imagen", "texto_alternativo"]


class ProductoResumenSerializer(serializers.ModelSerializer):
    """Versión compacta para carrito, reseñas y órdenes."""

    precio_con_descuento = serializers.SerializerMethodField()
    disponible = serializers.BooleanField(read_only=True)
    imagen_principal = serializers.SerializerMethodField()

    class Meta:
        model = Producto
        fields = ["id", "sku", "nombre", "marca", "precio", "precio_con_descuento",
                  "disponible", "imagen_principal"]

    @extend_schema_field(serializers.DecimalField(max_digits=10, decimal_places=2))
    def get_precio_con_descuento(self, objeto):
        return objeto.precio_con_descuento

    @extend_schema_field(serializers.CharField(allow_null=True))
    def get_imagen_principal(self, objeto):
        primera = objeto.imagenes.first()
        return primera.imagen if primera else None


class ProductoSerializer(serializers.ModelSerializer):
    """Catálogo: JSON técnico, imágenes, nested categoría, HATEOAS y calculados."""

    url = serializers.HyperlinkedIdentityField(view_name="producto-detail")
    categoria = CategoriaProductoSerializer(read_only=True)
    categoria_id = serializers.PrimaryKeyRelatedField(
        queryset=CategoriaProducto.objects.all(), source="categoria", write_only=True
    )
    vendedor = VendedorSerializer(read_only=True)
    vendedor_id = serializers.PrimaryKeyRelatedField(
        queryset=Vendedor.objects.all(), source="vendedor", write_only=True,
        required=False, allow_null=True,
    )
    imagenes = ImagenProductoSerializer(many=True, read_only=True)
    imagenes_data = serializers.ListField(
        child=serializers.URLField(), write_only=True, required=False
    )
    reseñas_url = serializers.HyperlinkedIdentityField(view_name="producto-resenas")
    precio_con_descuento = serializers.SerializerMethodField()
    rating_promedio = serializers.SerializerMethodField()
    disponible = serializers.SerializerMethodField()

    class Meta:
        model = Producto
        fields = [
            "id", "url", "sku", "nombre", "descripcion", "marca", "categoria",
            "categoria_id", "vendedor", "vendedor_id", "precio", "descuento_porcentaje",
            "precio_con_descuento", "stock", "disponible", "especificaciones_tecnicas",
            "imagenes", "imagenes_data", "rating_promedio", "reseñas_url", "fecha_creacion",
        ]
        read_only_fields = ["fecha_creacion"]

    def validate(self, datos):
        solicitud = self.context.get("request")
        if solicitud and getattr(solicitud.user, "tipo", None) == "vendedor":
            perfil = getattr(solicitud.user, "vendedor", None)
            if not perfil:
                raise serializers.ValidationError(
                    {"vendedor": "El usuario no tiene perfil de vendedor."}
                )
            datos["vendedor"] = perfil
        return datos

    def create(self, validated_data):
        urls = validated_data.pop("imagenes_data", [])
        producto = super().create(validated_data)
        for url in urls:
            ImagenProducto.objects.create(producto=producto, imagen=url)
        return producto

    def update(self, instancia, validated_data):
        urls = validated_data.pop("imagenes_data", None)
        producto = super().update(instancia, validated_data)
        if urls is not None:
            producto.imagenes.all().delete()
            for url in urls:
                ImagenProducto.objects.create(producto=producto, imagen=url)
        return producto

    @extend_schema_field(serializers.DecimalField(max_digits=10, decimal_places=2))
    def get_precio_con_descuento(self, objeto):
        return objeto.precio_con_descuento

    @extend_schema_field(serializers.BooleanField)
    def get_disponible(self, objeto):
        return objeto.stock > 0

    @extend_schema_field(serializers.FloatField)
    def get_rating_promedio(self, objeto):
        valor = getattr(objeto, "rating_promedio", None)
        if valor is None:
            valor = objeto.resenas.aggregate(promedio=Avg("calificacion"))["promedio"]
        return round(float(valor or 0), 2)


class CuponSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cupon
        fields = ["id", "codigo", "porcentaje_descuento", "activo"]


class ItemCarritoSerializer(serializers.ModelSerializer):
    producto = ProductoResumenSerializer(read_only=True)
    subtotal = serializers.SerializerMethodField()

    class Meta:
        model = ItemCarrito
        fields = ["id", "producto", "cantidad", "subtotal"]

    @extend_schema_field(serializers.DecimalField(max_digits=10, decimal_places=2))
    def get_subtotal(self, objeto):
        return objeto.producto.precio_con_descuento * objeto.cantidad


class CarritoSerializer(serializers.ModelSerializer):
    items = ItemCarritoSerializer(many=True, read_only=True)
    cupon = CuponSerializer(read_only=True)
    subtotal = serializers.SerializerMethodField()
    impuestos = serializers.SerializerMethodField()
    total = serializers.SerializerMethodField()
    total_con_descuento = serializers.SerializerMethodField()
    cantidad_items = serializers.SerializerMethodField()

    class Meta:
        model = Carrito
        fields = ["id", "activo", "items", "cupon", "subtotal", "impuestos", "total",
                  "total_con_descuento", "cantidad_items"]

    def _totales(self, objeto):
        return calcular_totales(list(objeto.items.select_related("producto")), objeto.cupon)

    @extend_schema_field(serializers.DecimalField(max_digits=10, decimal_places=2))
    def get_subtotal(self, objeto):
        return self._totales(objeto)["subtotal"]

    @extend_schema_field(serializers.DecimalField(max_digits=10, decimal_places=2))
    def get_impuestos(self, objeto):
        return self._totales(objeto)["impuestos"]

    @extend_schema_field(serializers.DecimalField(max_digits=10, decimal_places=2))
    def get_total(self, objeto):
        return self._totales(objeto)["total"]

    @extend_schema_field(serializers.DecimalField(max_digits=10, decimal_places=2))
    def get_total_con_descuento(self, objeto):
        return self._totales(objeto)["total_con_descuento"]

    @extend_schema_field(serializers.IntegerField)
    def get_cantidad_items(self, objeto):
        return self._totales(objeto)["cantidad_items"]


class AgregarItemSerializer(serializers.Serializer):
    producto_id = serializers.PrimaryKeyRelatedField(
        queryset=Producto.objects.all(), source="producto"
    )
    cantidad = serializers.IntegerField(min_value=1, default=1)


class ActualizarItemSerializer(serializers.Serializer):
    producto_id = serializers.PrimaryKeyRelatedField(
        queryset=Producto.objects.all(), source="producto"
    )
    cantidad = serializers.IntegerField(min_value=0)


class EliminarItemSerializer(serializers.Serializer):
    producto_id = serializers.PrimaryKeyRelatedField(
        queryset=Producto.objects.all(), source="producto"
    )


class CheckoutSerializer(serializers.Serializer):
    direccion_envio = serializers.CharField(min_length=5)
    metodo_pago = serializers.ChoiceField(choices=Orden.METODOS_PAGO)
    cupon_codigo = serializers.CharField(required=False, allow_blank=True)

    def validate_cupon_codigo(self, valor):
        resolver_cupon(valor)
        return valor


class ItemOrdenSerializer(serializers.ModelSerializer):
    class Meta:
        model = ItemOrden
        fields = ["id", "producto", "sku", "nombre", "precio_unitario", "cantidad", "subtotal"]


class OrdenSerializer(serializers.ModelSerializer):
    items = ItemOrdenSerializer(many=True, read_only=True)
    usuario = UsuarioResumenSerializer(read_only=True)
    tiempo_estimado_entrega = serializers.SerializerMethodField()

    class Meta:
        model = Orden
        fields = [
            "id", "usuario", "items", "direccion_envio", "metodo_pago", "estado", "total",
            "numero_seguimiento", "tiempo_estimado_entrega", "fecha_creacion", "fecha_actualizacion",
        ]
        read_only_fields = ["total", "numero_seguimiento", "fecha_creacion", "fecha_actualizacion"]

    @extend_schema_field(serializers.CharField)
    def get_tiempo_estimado_entrega(self, objeto):
        return tiempo_estimado_entrega(objeto).isoformat()


class CambiarEstadoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Orden
        fields = ["estado"]


class ResenaSerializer(serializers.ModelSerializer):
    usuario = UsuarioResumenSerializer(read_only=True)
    producto_id = serializers.PrimaryKeyRelatedField(
        queryset=Producto.objects.all(), source="producto", write_only=True
    )
    producto_info = ProductoResumenSerializer(source="producto", read_only=True)
    es_compra_verificada = serializers.SerializerMethodField()

    class Meta:
        model = Resena
        fields = [
            "id", "usuario", "producto_id", "producto_info", "calificacion", "titulo",
            "comentario", "fecha_creacion", "es_compra_verificada",
        ]
        read_only_fields = ["fecha_creacion"]

    def validate_calificacion(self, valor):
        if not 1 <= valor <= 5:
            raise serializers.ValidationError("La calificación debe estar entre 1 y 5.")
        return valor

    @extend_schema_field(serializers.BooleanField)
    def get_es_compra_verificada(self, objeto):
        return objeto.es_compra_verificada
