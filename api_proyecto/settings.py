"""Configuración central del proyecto de APIs REST (UNCP - Semana 13)."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = "django-insecure-uncp-semana13-apirest-practica-grupal-2026"
DEBUG = True
ALLOWED_HOSTS = ["*", "localhost", "127.0.0.1", "testserver"]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Terceros
    "rest_framework",
    "rest_framework.authtoken",
    "django_filters",
    "drf_spectacular",
    "corsheaders",
    # Proyecto
    "accounts",
    "biblioteca",
    "tecnomarket",
    "common",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",  # debe ir antes de CommonMiddleware
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "api_proyecto.urls"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]
WSGI_APPLICATION = "api_proyecto.wsgi.application"
ASGI_APPLICATION = "api_proyecto.asgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

AUTH_USER_MODEL = "accounts.Usuario"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "es-pe"
TIME_ZONE = "America/Lima"
USE_I18N = True
USE_TZ = True
STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------------------------------------------------------------------------
# Django REST Framework
# ---------------------------------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "common.authentication.CsrfExemptSessionAuthentication",
        "rest_framework.authentication.TokenAuthentication",
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_THROTTLE_RATES": {
        "anon": "100/hour",            # Caso 1 - catálogo público
        "anon_ecommerce": "60/hour",   # Caso 2 - catálogo público
        "user": "1000/hour",           # Caso 1 - usuarios autenticados
        "user_ecommerce": "2000/hour", # Caso 2 - usuarios autenticados
        "burst": "20/min",             # Anti-scraping (ambos casos)
        "checkout": "10/hour",         # Anti-abuso de checkout
        "search": "100/hour",          # Búsquedas
    },
    "EXCEPTION_HANDLER": "common.exceptions.handler_con_registro",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "API REST UNCP - Biblioteca y TecnoMarket Perú",
    "DESCRIPTION": (
        "Documentación OpenAPI 3.0 de los dos casos de la Práctica Grupal Semana 13. "
        "Incluye autenticación por Token/Session/JWT, filtrado, paginación y throttling."
    ),
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "SWAGGER_UI_SETTINGS": {
        "deepLinking": True,
        "persistAuthorization": True,
        "displayOperationId": True,
    },
    "ENUM_NAME_OVERRIDES": {
        "TipoUsuarioEnum": "accounts.models.Usuario.TIPO_CHOICES",
        "EstadoPrestamoEnum": "biblioteca.models.Prestamo.ESTADOS",
        "EstadoOrdenEnum": "tecnomarket.models.Orden.ESTADOS",
        "MetodoPagoEnum": "tecnomarket.models.Orden.METODOS_PAGO",
    },
    "TAGS": [
        {"name": "Biblioteca - Libros", "description": "Catálogo de la Biblioteca Central UNCP"},
        {"name": "Biblioteca - Préstamos", "description": "Registro, devolución y vencimientos"},
        {"name": "Biblioteca - Usuarios", "description": "Perfiles públicos y privados"},
        {"name": "E-commerce - Productos", "description": "Catálogo de TecnoMarket Perú"},
        {"name": "E-commerce - Carrito", "description": "Carrito de compras y checkout"},
        {"name": "E-commerce - Órdenes", "description": "Órdenes y estados de envío"},
        {"name": "E-commerce - Reseñas", "description": "Reseñas de compras verificadas"},
        {"name": "Autenticación", "description": "Token DRF y JWT (SimpleJWT)"},
    ],
}

# ---------------------------------------------------------------------------
# CORS: orígenes autorizados por los dos casos
# ---------------------------------------------------------------------------
CORS_ALLOWED_ORIGINS = [
    "https://campus.uncp.edu.pe",
    "https://appmovil.uncp.edu.pe",
    "https://tecnomarket.pe",
    "https://app.tecnomarket.pe",
    "https://admin.tecnomarket.pe",
]
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_HEADERS = [
    "accept", "accept-encoding", "authorization", "content-type",
    "dnt", "origin", "user-agent", "x-csrftoken", "x-requested-with",
]

# ---------------------------------------------------------------------------
# Registro de eventos de seguridad (throttling / errores de API)
# ---------------------------------------------------------------------------
LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "simple": {"format": "%(asctime)s [%(levelname)s] %(name)s: %(message)s"},
    },
    "handlers": {
        "archivo": {
            "class": "logging.FileHandler",
            "filename": str(LOG_DIR / "seguridad.log"),
            "formatter": "simple",
        },
    },
    "loggers": {
        "seguridad.throttles": {
            "handlers": ["archivo"], "level": "WARNING", "propagate": True,
        },
        "seguridad.api": {
            "handlers": ["archivo"], "level": "WARNING", "propagate": True,
        },
    },
}
