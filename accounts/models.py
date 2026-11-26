from django.contrib.auth.models import AbstractUser
from django.db import models


class Usuario(AbstractUser):
    """Usuario único del proyecto, compartido por ambos casos de estudio."""

    TIPO_CHOICES = [
        ("administrador", "Administrador"),
        ("bibliotecario", "Bibliotecario"),
        ("estudiante", "Estudiante"),
        ("docente", "Docente/Investigador"),
        ("cliente", "Cliente"),
        ("vendedor", "Vendedor"),
    ]

    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES, default="cliente")
    carrera = models.CharField(max_length=120, blank=True)
    telefono = models.CharField(max_length=20, blank=True)
    carnet = models.CharField(max_length=30, blank=True, null=True, unique=True)

    class Meta:
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"
        ordering = ["id"]

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_tipo_display()})"

    @property
    def nombre_completo(self):
        return self.get_full_name() or self.username

    @property
    def es_personal_biblioteca(self):
        return self.tipo in ("bibliotecario", "administrador") or self.is_superuser or self.is_staff

    @property
    def es_vendedor(self):
        return self.tipo in ("vendedor", "administrador") or self.is_superuser
