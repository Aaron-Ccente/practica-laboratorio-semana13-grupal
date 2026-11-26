"""Modelos del Caso 1: Biblioteca Central UNCP."""
from datetime import date
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Autor(models.Model):
    nombre = models.CharField(max_length=150)
    nacionalidad = models.CharField(max_length=80, blank=True)
    biografia = models.TextField(blank=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class Categoria(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    descripcion = models.TextField(blank=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class Libro(models.Model):
    isbn = models.CharField(max_length=17, unique=True)
    titulo = models.CharField(max_length=250)
    autor = models.ForeignKey(Autor, on_delete=models.PROTECT, related_name="libros")
    editorial = models.CharField(max_length=120)
    anio = models.PositiveIntegerField(validators=[MinValueValidator(1450)])
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, related_name="libros")
    stock = models.PositiveIntegerField(default=1)
    estante = models.CharField(max_length=20)
    piso = models.PositiveIntegerField(default=1)
    fecha_registro = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha_registro", "id"]

    def __str__(self):
        return f"{self.titulo} ({self.anio})"

    @property
    def ubicacion(self):
        return f"Piso {self.piso} - Estante {self.estante}"

    @property
    def disponible(self):
        return self.stock > 0


class Prestamo(models.Model):
    ESTADOS = [
        ("activo", "Activo"),
        ("devuelto", "Devuelto"),
        ("vencido", "Vencido"),
    ]

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                related_name="prestamos")
    libro = models.ForeignKey(Libro, on_delete=models.PROTECT, related_name="prestamos")
    fecha_prestamo = models.DateField(default=date.today)
    fecha_devolucion = models.DateField()
    fecha_devolucion_real = models.DateField(null=True, blank=True)
    estado = models.CharField(max_length=10, choices=ESTADOS, default="activo")

    class Meta:
        ordering = ["-fecha_prestamo", "-id"]

    def __str__(self):
        return f"{self.usuario.username} - {self.libro.titulo} ({self.estado})"

    def save(self, *args, **kwargs):
        if self.estado == "activo" and self.fecha_devolucion < date.today():
            self.estado = "vencido"
        super().save(*args, **kwargs)

    @property
    def esta_vencido(self):
        return self.estado == "vencido" or (
            self.estado == "activo" and self.fecha_devolucion < date.today()
        )

    @property
    def dias_restantes(self):
        if self.estado == "devuelto":
            return 0
        return (self.fecha_devolucion - date.today()).days

    @property
    def multa(self):
        if self.estado == "devuelto" or not self.esta_vencido:
            return Decimal("0.00")
        dias = max(0, (date.today() - self.fecha_devolucion).days)
        return Decimal("2.00") * dias
