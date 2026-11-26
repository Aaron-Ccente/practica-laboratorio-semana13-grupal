"""ViewSets, acciones personalizadas y permisos del Caso 1."""
from datetime import date

from django.db import transaction
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response

from accounts.models import Usuario
from common.pagination import CatalogoPagination
from common.permissions import EsOwnerOAdmin
from common.throttles import AnonCatalogoThrottle, BurstThrottle, UsuarioApiThrottle
from .filters import LibroFilter
from .models import Autor, Categoria, Libro, Prestamo
from .permissions import EsBibliotecarioOAdmin, PuedeCrearPrestamo
from .serializers import (
    AutorSerializer, CategoriaSerializer, LibroSerializer,
    PrestamoSerializer, UsuarioPrivadoSerializer,
)


@extend_schema(tags=["Biblioteca - Libros"])
class LibroViewSet(viewsets.ModelViewSet):
    """CRUD del catálogo con filtrado, búsqueda y ordenamiento."""

    queryset = Libro.objects.select_related("autor", "categoria").all()
    serializer_class = LibroSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = LibroFilter
    search_fields = ["titulo", "autor__nombre", "isbn", "editorial"]
    ordering_fields = ["titulo", "anio", "editorial", "stock"]
    pagination_class = CatalogoPagination
    throttle_classes = [AnonCatalogoThrottle, UsuarioApiThrottle, BurstThrottle]

    def get_permissions(self):
        if self.action in ("create", "update", "partial_update"):
            return [EsBibliotecarioOAdmin()]
        if self.action == "destroy":
            return [IsAdminUser()]
        return [AllowAny()]


@extend_schema(tags=["Biblioteca - Libros"])
class AutorViewSet(viewsets.ModelViewSet):
    queryset = Autor.objects.all()
    serializer_class = AutorSerializer
    search_fields = ["nombre", "nacionalidad"]

    def get_permissions(self):
        if self.action in ("create", "update", "partial_update", "destroy"):
            return [EsBibliotecarioOAdmin()]
        return [AllowAny()]


@extend_schema(tags=["Biblioteca - Libros"])
class CategoriaViewSet(viewsets.ModelViewSet):
    queryset = Categoria.objects.all()
    serializer_class = CategoriaSerializer
    search_fields = ["nombre"]

    def get_permissions(self):
        if self.action in ("create", "update", "partial_update", "destroy"):
            return [EsBibliotecarioOAdmin()]
        return [AllowAny()]


@extend_schema(tags=["Biblioteca - Préstamos"])
class PrestamoViewSet(viewsets.ModelViewSet):
    """Préstamos: límite de 5 activos, devolución y listado de vencidos."""

    serializer_class = PrestamoSerializer
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ["estado", "usuario", "libro"]
    ordering_fields = ["fecha_prestamo", "fecha_devolucion", "estado"]
    throttle_classes = [UsuarioApiThrottle, BurstThrottle]

    def get_queryset(self):
        consulta = Prestamo.objects.select_related(
            "usuario", "libro", "libro__autor", "libro__categoria"
        ).all()
        usuario = self.request.user
        if getattr(usuario, "is_authenticated", False) and (
            usuario.es_personal_biblioteca
        ):
            return consulta
        if getattr(usuario, "is_authenticated", False):
            return consulta.filter(usuario=usuario)
        return consulta.none()

    def get_permissions(self):
        if self.action == "create":
            return [PuedeCrearPrestamo()]
        if self.action in ("devolver", "vencidos"):
            return [EsBibliotecarioOAdmin()]
        if self.action in ("update", "partial_update", "destroy"):
            return [IsAdminUser()]
        return [IsAuthenticated(), EsOwnerOAdmin()]

    @extend_schema(
        request=None,
        responses={200: PrestamoSerializer},
        description="Marca un préstamo como devuelto y devuelve una unidad al stock.",
    )
    @action(detail=True, methods=["post"])
    def devolver(self, request, pk=None):
        prestamo = self.get_object()
        if prestamo.estado == "devuelto":
            return Response(
                {"detail": "El préstamo ya estaba devuelto."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        with transaction.atomic():
            libro = Libro.objects.select_for_update().get(pk=prestamo.libro_id)
            libro.stock += 1
            libro.save(update_fields=["stock"])
            prestamo.estado = "devuelto"
            prestamo.fecha_devolucion_real = date.today()
            prestamo.save(update_fields=["estado", "fecha_devolucion_real"])
        return Response(self.get_serializer(prestamo).data)

    @extend_schema(
        responses={200: PrestamoSerializer(many=True)},
        description="Lista los préstamos con fecha de devolución vencida.",
    )
    @action(detail=False, methods=["get"])
    def vencidos(self, request):
        consulta = self.get_queryset().filter(
            estado__in=["activo", "vencido"], fecha_devolucion__lt=date.today()
        )
        pagina = self.paginate_queryset(consulta)
        if pagina is not None:
            return self.get_paginated_response(self.get_serializer(pagina, many=True).data)
        return Response(self.get_serializer(consulta, many=True).data)


@extend_schema(tags=["Biblioteca - Usuarios"])
class UsuarioViewSet(viewsets.ReadOnlyModelViewSet):
    """Listado (solo admin), detalle propio/admin y perfil autenticado."""

    queryset = Usuario.objects.filter(
        tipo__in=["estudiante", "docente", "bibliotecario", "administrador"]
    )
    throttle_classes = [UsuarioApiThrottle, BurstThrottle]

    def get_permissions(self):
        if self.action == "list":
            return [IsAdminUser()]
        if self.action == "perfil":
            return [IsAuthenticated()]
        return [IsAuthenticated(), EsOwnerOAdmin()]

    def get_serializer_class(self):
        return UsuarioPrivadoSerializer

    @extend_schema(responses={200: UsuarioPrivadoSerializer})
    @action(detail=False, methods=["get"])
    def perfil(self, request):
        return Response(self.get_serializer(request.user).data)

    @extend_schema(responses={200: UsuarioPrivadoSerializer})
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @extend_schema(responses={200: UsuarioPrivadoSerializer(many=True)})
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)
