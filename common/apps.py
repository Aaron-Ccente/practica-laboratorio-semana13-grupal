from django.apps import AppConfig


class CommonConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "common"
    verbose_name = "Componentes compartidos"

    def ready(self):
        # Registra las extensiones de OpenAPI (esquemas de autenticación).
        from . import schema  # noqa: F401
