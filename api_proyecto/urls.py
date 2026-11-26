from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView,
)
from rest_framework.authtoken.views import obtain_auth_token
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from accounts.views import RegistroView
from biblioteca.views import (
    AutorViewSet, CategoriaViewSet, LibroViewSet, PrestamoViewSet, UsuarioViewSet,
)
from tecnomarket.views import (
    CategoriaProductoViewSet, CarritoViewSet, OrdenViewSet,
    ProductoViewSet, ResenaViewSet, VendedorViewSet,
)


class ResenaAliasViewSet(ResenaViewSet):
    """Alias ASCII (/api/resenas/) para clientes que no codifican 'ñ'."""

    schema = None


router = DefaultRouter()
# Caso 1 - Biblioteca
router.register("libros", LibroViewSet, basename="libro")
router.register("autores", AutorViewSet, basename="autor")
router.register("categorias", CategoriaViewSet, basename="categoria")
router.register("prestamos", PrestamoViewSet, basename="prestamo")
router.register("usuarios", UsuarioViewSet, basename="usuario")
# Caso 2 - TecnoMarket
router.register("productos", ProductoViewSet, basename="producto")
router.register("categorias-productos", CategoriaProductoViewSet, basename="categoriaproducto")
router.register("vendedores", VendedorViewSet, basename="vendedor")
router.register("carrito", CarritoViewSet, basename="carrito")
router.register("ordenes", OrdenViewSet, basename="orden")
router.register("reseñas", ResenaViewSet, basename="resena")
router.register("resenas", ResenaAliasViewSet, basename="resena_alias")

urlpatterns = [
    path("admin/", admin.site.urls),
    # Documentación automática (OpenAPI 3.0)
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    # Autenticación
    path("api/auth/token/", obtain_auth_token, name="api-token"),
    path("api/auth/jwt/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/auth/jwt/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/auth/registro/", RegistroView.as_view(), name="registro"),
    # Recursos
    path("api/", include(router.urls)),
]
