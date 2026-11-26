"""Serializadores avanzados del Caso 1 (RF1, RF2 y RF3)."""
from datetime import date

from django.db import transaction
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from accounts.models import Usuario
from accounts.serializers import UsuarioResumenSerializer
from .models import Autor, Categoria, Libro, Prestamo


class AutorSerializer(serializers.ModelSerializer):
    url = serializers.HyperlinkedIdentityField(view_name="autor-detail")

    class Meta:
        model = Autor
        fields = ["id", "url", "nombre", "nacionalidad", "biografia"]


class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categoria
        fields = ["id", "nombre", "slug", "descripcion"]


class LibroResumenSerializer(serializers.ModelSerializer):
    """Representación compacta usada dentro de un préstamo."""

    autor = serializers.StringRelatedField(read_only=True)
    disponible = serializers.BooleanField(read_only=True)

    class Meta:
        model = Libro
        fields = ["id", "isbn", "titulo", "autor", "editorial", "anio", "disponible"]


class LibroSerializer(serializers.ModelSerializer):
    """Serialización avanzada: nested autor, campo calculado e HATEOAS."""

    url = serializers.HyperlinkedIdentityField(view_name="libro-detail")
    autor = AutorSerializer(read_only=True)                       # nested serialization
    autor_id = serializers.PrimaryKeyRelatedField(
        queryset=Autor.objects.all(), source="autor", write_only=True
    )
    categoria = CategoriaSerializer(read_only=True)
    categoria_id = serializers.PrimaryKeyRelatedField(
        queryset=Categoria.objects.all(), source="categoria", write_only=True
    )
    disponible = serializers.SerializerMethodField()              # campo calculado
    ubicacion = serializers.SerializerMethodField()

    class Meta:
        model = Libro
        fields = [
            "id", "url", "isbn", "titulo", "autor", "autor_id", "editorial", "anio",
            "categoria", "categoria_id", "stock", "ubicacion", "disponible",
        ]

    @extend_schema_field(serializers.BooleanField)
    def get_disponible(self, objeto):
        return objeto.stock > 0

    @extend_schema_field(serializers.CharField)
    def get_ubicacion(self, objeto):
        return objeto.ubicacion

    def validate_isbn(self, valor):
        if not valor.replace("-", "").isdigit() or len(valor.replace("-", "")) not in (10, 13):
            raise serializers.ValidationError("El ISBN debe tener 10 o 13 dígitos.")
        return valor


class PrestamoSerializer(serializers.ModelSerializer):
    """Préstamo con validaciones de negocio y campos calculados (RF2)."""

    url = serializers.HyperlinkedIdentityField(view_name="prestamo-detail")
    usuario = UsuarioResumenSerializer(read_only=True)
    usuario_id = serializers.PrimaryKeyRelatedField(
        queryset=Usuario.objects.all(), source="usuario", write_only=True, required=False
    )
    libro = LibroResumenSerializer(read_only=True)
    libro_id = serializers.PrimaryKeyRelatedField(
        queryset=Libro.objects.all(), source="libro", write_only=True
    )
    dias_restantes = serializers.SerializerMethodField()
    multa = serializers.SerializerMethodField()

    class Meta:
        model = Prestamo
        fields = [
            "id", "url", "usuario", "usuario_id", "libro", "libro_id",
            "fecha_prestamo", "fecha_devolucion", "estado", "dias_restantes", "multa",
        ]
        read_only_fields = ["fecha_prestamo", "estado"]

    def validate(self, datos):
        instancia = self.instance
        solicitud = self.context.get("request")
        usuario = datos.get("usuario")
        if usuario is None:
            usuario = instancia.usuario if instancia else getattr(solicitud, "user", None)
        libro = datos.get("libro") or (instancia.libro if instancia else None)
        fecha = datos.get("fecha_devolucion") or (instancia.fecha_devolucion if instancia else None)

        if usuario is None or not getattr(usuario, "is_authenticated", False):
            raise serializers.ValidationError("Debe indicar un usuario válido.")
        if libro is None:
            raise serializers.ValidationError("Debe indicar un libro válido.")
        if fecha is None or fecha <= date.today():
            raise serializers.ValidationError("La fecha de devolución debe ser futura.")

        if instancia is None:
            activos = Prestamo.objects.filter(usuario=usuario, estado="activo").count()
            if activos >= 5:
                raise serializers.ValidationError(
                    {"usuario": "El usuario no puede tener más de 5 préstamos activos."}
                )
            if libro.stock <= 0:
                raise serializers.ValidationError(
                    {"libro": "El libro no tiene stock disponible."}
                )
        datos.setdefault("usuario", usuario)
        return datos

    @transaction.atomic
    def create(self, validated_data):
        libro = Libro.objects.select_for_update().get(pk=validated_data["libro"].pk)
        if libro.stock <= 0:
            raise serializers.ValidationError({"libro": "El libro no tiene stock disponible."})
        libro.stock -= 1
        libro.save(update_fields=["stock"])
        return super().create(validated_data)

    @extend_schema_field(serializers.IntegerField)
    def get_dias_restantes(self, objeto):
        return objeto.dias_restantes

    @extend_schema_field(serializers.CharField)
    def get_multa(self, objeto):
        return f"S/ {objeto.multa:.2f}"


class UsuarioPrivadoSerializer(serializers.ModelSerializer):
    """Vista privada (RF3): datos de contacto, contador e historial."""

    nombre = serializers.CharField(source="nombre_completo", read_only=True)
    prestamos_activos = serializers.SerializerMethodField()
    historial_prestamos = serializers.SerializerMethodField()

    class Meta:
        model = Usuario
        fields = [
            "id", "username", "nombre", "tipo", "carrera", "email", "telefono",
            "prestamos_activos", "historial_prestamos",
        ]

    @extend_schema_field(serializers.IntegerField)
    def get_prestamos_activos(self, objeto):
        return objeto.prestamos.filter(estado="activo").count()

    @extend_schema_field(PrestamoSerializer(many=True))
    def get_historial_prestamos(self, objeto):
        return PrestamoSerializer(
            objeto.prestamos.select_related("libro__autor")[:20],
            many=True, context=self.context,
        ).data
