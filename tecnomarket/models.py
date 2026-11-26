"""Modelos del Caso 2: TecnoMarket Perú."""
from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class CategoriaProducto(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    descripcion = models.TextField(blank=True)
    imagen = models.URLField(blank=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class Vendedor(models.Model):
    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                   related_name="vendedor")
    nombre_tienda = models.CharField(max_length=150)
    ruc = models.CharField(max_length=11, blank=True)

    def __str__(self):
        return self.nombre_tienda


class Producto(models.Model):
    sku = models.CharField(max_length=40, unique=True)
    nombre = models.CharField(max_length=200)
    descripcion = models.TextField(blank=True)
    marca = models.CharField(max_length=80)
    categoria = models.ForeignKey(CategoriaProducto, on_delete=models.PROTECT,
                                  related_name="productos")
    vendedor = models.ForeignKey(Vendedor, on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name="productos")
    precio = models.DecimalField(max_digits=10, decimal_places=2)
    descuento_porcentaje = models.PositiveIntegerField(default=0,
        validators=[MaxValueValidator(100)])
    stock = models.PositiveIntegerField(default=0)
    especificaciones_tecnicas = models.JSONField(default=dict, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha_creacion", "id"]

    def __str__(self):
        return f"{self.sku} - {self.nombre}"

    @property
    def disponible(self):
        return self.stock > 0

    @property
    def precio_con_descuento(self):
        descuento = self.precio * Decimal(self.descuento_porcentaje) / Decimal(100)
        return (self.precio - descuento).quantize(Decimal("0.01"))


class ImagenProducto(models.Model):
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE, related_name="imagenes")
    imagen = models.URLField()
    texto_alternativo = models.CharField(max_length=150, blank=True)

    def __str__(self):
        return f"Imagen de {self.producto.nombre}"


class Cupon(models.Model):
    codigo = models.CharField(max_length=30, unique=True)
    porcentaje_descuento = models.DecimalField(max_digits=5, decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)])
    activo = models.BooleanField(default=True)

    def __str__(self):
        return self.codigo


class Carrito(models.Model):
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                related_name="carritos")
    cupon = models.ForeignKey(Cupon, on_delete=models.SET_NULL, null=True, blank=True)
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["usuario"], condition=models.Q(activo=True),
                                    name="un_solo_carrito_activo_por_usuario"),
        ]

    def __str__(self):
        return f"Carrito de {self.usuario.username}"


class ItemCarrito(models.Model):
    carrito = models.ForeignKey(Carrito, on_delete=models.CASCADE, related_name="items")
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE)
    cantidad = models.PositiveIntegerField(default=1)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["carrito", "producto"],
                                    name="producto_unico_por_carrito"),
        ]

    def __str__(self):
        return f"{self.cantidad} x {self.producto.nombre}"


class Orden(models.Model):
    ESTADOS = [
        ("pendiente", "Pendiente"),
        ("pagada", "Pagada"),
        ("enviada", "Enviada"),
        ("entregada", "Entregada"),
        ("cancelada", "Cancelada"),
    ]
    METODOS_PAGO = [
        ("culqi", "Culqi"),
        ("mercadopago", "MercadoPago"),
        ("niubiz", "Niubiz"),
        ("contra_entrega", "Contra entrega"),
    ]

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                related_name="ordenes")
    direccion_envio = models.TextField()
    metodo_pago = models.CharField(max_length=20, choices=METODOS_PAGO)
    estado = models.CharField(max_length=12, choices=ESTADOS, default="pendiente")
    total = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    numero_seguimiento = models.CharField(max_length=40, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-fecha_creacion", "-id"]

    def __str__(self):
        return f"Orden #{self.pk} - {self.usuario.username}"


class ItemOrden(models.Model):
    """Snapshot del producto al momento de la compra (precio histórico)."""

    orden = models.ForeignKey(Orden, on_delete=models.CASCADE, related_name="items")
    producto = models.ForeignKey(Producto, on_delete=models.SET_NULL, null=True)
    sku = models.CharField(max_length=40)
    nombre = models.CharField(max_length=200)
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    cantidad = models.PositiveIntegerField()
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)

    def save(self, *args, **kwargs):
        self.subtotal = (self.precio_unitario * self.cantidad).quantize(Decimal("0.01"))
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.cantidad} x {self.nombre}"


class Resena(models.Model):
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                related_name="resenas")
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE, related_name="resenas")
    calificacion = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    titulo = models.CharField(max_length=150)
    comentario = models.TextField()
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha_creacion", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["usuario", "producto"],
                                    name="una_resena_por_usuario_y_producto"),
        ]

    def __str__(self):
        return f"{self.calificacion}* {self.titulo}"

    @property
    def es_compra_verificada(self):
        return self.usuario.ordenes.filter(
            items__producto_id=self.producto_id
        ).exclude(estado="cancelada").exists()
