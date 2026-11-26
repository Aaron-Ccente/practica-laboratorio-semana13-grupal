from rest_framework import serializers

from .models import Usuario


class RegistroSerializer(serializers.ModelSerializer):
    """Registro público de cuentas (estudiante o cliente)."""

    password = serializers.CharField(write_only=True, min_length=8, style={"input_type": "password"})

    class Meta:
        model = Usuario
        fields = ["id", "username", "password", "email", "first_name", "last_name",
                  "tipo", "carrera", "telefono"]

    def validate_tipo(self, valor):
        if valor not in ("estudiante", "cliente"):
            raise serializers.ValidationError("El registro público solo permite estudiante o cliente.")
        return valor

    def create(self, validated_data):
        clave = validated_data.pop("password")
        usuario = Usuario(**validated_data)
        usuario.set_password(clave)
        usuario.save()
        return usuario


class UsuarioResumenSerializer(serializers.ModelSerializer):
    """Vista pública: nombre, tipo y carrera (RF3 - Caso 1)."""

    nombre = serializers.CharField(source="nombre_completo", read_only=True)

    class Meta:
        model = Usuario
        fields = ["id", "nombre", "tipo", "carrera"]
