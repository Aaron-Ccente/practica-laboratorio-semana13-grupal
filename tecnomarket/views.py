"""ViewSets y acciones personalizadas del Caso 2 (TecnoMarket Perú)."""
from django.db import transaction
from django.db.models import Avg, FloatField, Value
from django.db.models.functions import Coalesce
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response

from common.pagination import OrdenesPagination, ProductosPagination
from common.permissions import EsOwnerOAdmin, EsOwnerOrReadOnly
from common.throttles import (
    AnonEcommerceThrottle, BurstThrottle, CheckoutThrottle,
    SearchThrottle, UsuarioEcommerceThrottle,
)
from .filters import ProductoFilter
from .models import Carrito, CategoriaProducto, ItemCarrito, Orden, Producto, Resena, Vendedor
from .permissions import (
    EsCompradorVerificado, EsVendedorDelProductoOAdmin, EsVendedorOAdmin,
)
from .serializers import (
    AgregarItemSerializer, ActualizarItemSerializer, CambiarEstadoSerializer,
    CarritoSerializer, CategoriaProductoSerializer, CheckoutSerializer,
    EliminarItemSerializer, OrdenSerializer, ProductoSerializer, ResenaSerializer,
    VendedorSerializer,
)
from .services import aplicar_estado, cancelar_orden, checkout, obtener_carrito


@extend_schema(tags=["E-commerce - Productos"])
class ProductoViewSet(viewsets.ModelViewSet):
    """Catálogo con rating anotado, búsqueda, filtros y acciones de reseñas."""

    serializer_class = ProductoSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = ProductoFilter
    search_fields = ["nombre", "descripcion", "marca", "sku"]
    ordering_fields = ["nombre", "precio", "rating_promedio", "fecha_creacion", "stock"]
    pagination_class = ProductosPagination
    throttle_classes = [AnonEcommerceThrottle, UsuarioEcommerceThrottle, BurstThrottle]

    def get_queryset(self):
        return Producto.objects.select_related(
            "categoria", "vendedor", "vendedor__usuario"
        ).prefetch_related("imagenes").order_by("-fecha_creacion", "id").annotate(
            rating_promedio=Coalesce(
                Avg("resenas__calificacion"), Value(0.0), output_field=FloatField()
            )
        )

    def get_permissions(self):
        if self.action == "create":
            return [EsVendedorOAdmin()]
        if self.action in ("update", "partial_update"):
            return [IsAuthenticated(), EsVendedorDelProductoOAdmin()]
        if self.action == "destroy":
            return [IsAdminUser()]
        return [AllowAny()]

    def get_throttles(self):
        limitadores = super().get_throttles()
        if self.request.query_params.get("search"):
            limitadores.append(SearchThrottle())
        return limitadores

    @extend_schema(responses={200: ResenaSerializer(many=True)},
                   description="Reseñas publicadas de un producto específico.")
    @action(detail=True, methods=["get"], url_path="reseñas")
    def resenas(self, request, pk=None):
        producto = self.get_object()
        consulta = Resena.objects.filter(producto=producto).select_related("usuario")
        pagina = self.paginate_queryset(consulta)
        if pagina is not None:
            return self.get_paginated_response(ResenaSerializer(
                pagina, many=True, context=self.get_serializer_context()
            ).data)
        return Response(ResenaSerializer(
            consulta, many=True, context=self.get_serializer_context()
        ).data)


@extend_schema(tags=["E-commerce - Productos"])
class CategoriaProductoViewSet(viewsets.ModelViewSet):
    queryset = CategoriaProducto.objects.all()
    serializer_class = CategoriaProductoSerializer
    search_fields = ["nombre"]

    def get_permissions(self):
        if self.action in ("create", "update", "partial_update", "destroy"):
            return [IsAdminUser()]
        return [AllowAny()]


@extend_schema(tags=["E-commerce - Productos"])
class VendedorViewSet(viewsets.ModelViewSet):
    queryset = Vendedor.objects.select_related("usuario").all()
    serializer_class = VendedorSerializer
    search_fields = ["nombre_tienda", "usuario__username"]

    def get_permissions(self):
        if self.action in ("create", "update", "partial_update", "destroy"):
            return [IsAdminUser()]
        return [AllowAny()]


@extend_schema(tags=["E-commerce - Carrito"])
class CarritoViewSet(viewsets.GenericViewSet):
    """Un carrito activo por usuario con acciones de negocio."""

    serializer_class = CarritoSerializer
    permission_classes = [IsAuthenticated]
    throttle_classes = [UsuarioEcommerceThrottle, BurstThrottle]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Carrito.objects.none()
        return Carrito.objects.filter(usuario=self.request.user, activo=True)

    def get_object(self):
        return obtener_carrito(self.request.user)

    def get_throttles(self):
        limitadores = super().get_throttles()
        if self.action == "checkout":
            limitadores.append(CheckoutThrottle())
        return limitadores

    @extend_schema(responses={200: CarritoSerializer})
    def list(self, request):
        return Response(self.get_serializer(self.get_object()).data)

    def _validar_stock(self, producto, cantidad):
        if cantidad > producto.stock:
            return Response(
                {"cantidad": f"Stock insuficiente. Disponible: {producto.stock}."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return None

    @extend_schema(request=AgregarItemSerializer, responses={200: CarritoSerializer})
    @action(detail=False, methods=["post"])
    def agregar(self, request):
        serializador = AgregarItemSerializer(data=request.data)
        serializador.is_valid(raise_exception=True)
        carrito = self.get_object()
        producto = serializador.validated_data["producto"]
        cantidad = serializador.validated_data["cantidad"]
        item = carrito.items.filter(producto=producto).first()
        total_deseado = cantidad + (item.cantidad if item else 0)
        error = self._validar_stock(producto, total_deseado)
        if error:
            return error
        if item:
            item.cantidad = total_deseado
            item.save(update_fields=["cantidad"])
        else:
            ItemCarrito.objects.create(carrito=carrito, producto=producto, cantidad=cantidad)
        return Response(self.get_serializer(carrito).data, status=status.HTTP_201_CREATED)

    @extend_schema(request=ActualizarItemSerializer, responses={200: CarritoSerializer})
    @action(detail=False, methods=["post"])
    def actualizar(self, request):
        serializador = ActualizarItemSerializer(data=request.data)
        serializador.is_valid(raise_exception=True)
        carrito = self.get_object()
        producto = serializador.validated_data["producto"]
        cantidad = serializador.validated_data["cantidad"]
        item = carrito.items.filter(producto=producto).first()
        if not item:
            return Response({"detail": "El producto no está en el carrito."},
                            status=status.HTTP_404_NOT_FOUND)
        if cantidad == 0:
            item.delete()
        else:
            error = self._validar_stock(producto, cantidad)
            if error:
                return error
            item.cantidad = cantidad
            item.save(update_fields=["cantidad"])
        return Response(self.get_serializer(carrito).data)

    @extend_schema(request=EliminarItemSerializer, responses={200: CarritoSerializer})
    @action(detail=False, methods=["post"])
    def eliminar(self, request):
        serializador = EliminarItemSerializer(data=request.data)
        serializador.is_valid(raise_exception=True)
        carrito = self.get_object()
        eliminados, _ = carrito.items.filter(
            producto=serializador.validated_data["producto"]
        ).delete()
        if not eliminados:
            return Response({"detail": "El producto no está en el carrito."},
                            status=status.HTTP_404_NOT_FOUND)
        return Response(self.get_serializer(carrito).data)

    @extend_schema(request=None, responses={200: CarritoSerializer})
    @action(detail=False, methods=["post"])
    def vaciar(self, request):
        carrito = self.get_object()
        carrito.items.all().delete()
        return Response(self.get_serializer(carrito).data)

    @extend_schema(request=CheckoutSerializer, responses={201: OrdenSerializer},
                   description="Convierte el carrito activo en una orden con snapshots.")
    @action(detail=False, methods=["post"])
    def checkout(self, request):
        serializador = CheckoutSerializer(data=request.data)
        serializador.is_valid(raise_exception=True)
        orden = checkout(
            self.get_object(),
            serializador.validated_data["direccion_envio"],
            serializador.validated_data["metodo_pago"],
            serializador.validated_data.get("cupon_codigo"),
        )
        return Response(
            OrdenSerializer(orden, context=self.get_serializer_context()).data,
            status=status.HTTP_201_CREATED,
        )


@extend_schema(tags=["E-commerce - Órdenes"])
class OrdenViewSet(viewsets.ModelViewSet):
    """Órdenes: propietario consulta, vendedor/admin cambian estado."""

    serializer_class = OrdenSerializer
    pagination_class = OrdenesPagination
    throttle_classes = [UsuarioEcommerceThrottle, BurstThrottle]

    def get_queryset(self):
        consulta = Orden.objects.select_related("usuario").prefetch_related("items")
        if getattr(self, "swagger_fake_view", False):
            return consulta.none()
        if self.request.user.is_superuser or self.request.user.is_staff:
            return consulta
        return consulta.filter(usuario=self.request.user)

    def get_throttles(self):
        limitadores = super().get_throttles()
        if self.action == "create":
            limitadores.append(CheckoutThrottle())
        return limitadores

    def get_serializer_class(self):
        if self.action in ("update", "partial_update"):
            return CambiarEstadoSerializer
        return OrdenSerializer

    def get_permissions(self):
        if self.action == "create":
            return [IsAuthenticated()]
        if self.action in ("update", "partial_update"):
            return [IsAuthenticated(), EsVendedorDelProductoOAdmin()]
        if self.action == "destroy":
            return [IsAdminUser()]
        if self.action == "cancelar":
            return [IsAuthenticated(), EsOwnerOAdmin()]
        return [IsAuthenticated(), EsOwnerOAdmin()]

    @extend_schema(request=CheckoutSerializer, responses={201: OrdenSerializer})
    def create(self, request, *args, **kwargs):
        serializador = CheckoutSerializer(data=request.data)
        serializador.is_valid(raise_exception=True)
        carrito = obtener_carrito(request.user)
        orden = checkout(
            carrito,
            serializador.validated_data["direccion_envio"],
            serializador.validated_data["metodo_pago"],
            serializador.validated_data.get("cupon_codigo"),
        )
        return Response(
            OrdenSerializer(orden, context=self.get_serializer_context()).data,
            status=status.HTTP_201_CREATED,
        )

    def perform_update(self, serializer):
        aplicar_estado(serializer.instance, serializer.validated_data["estado"])

    @extend_schema(request=None, responses={200: OrdenSerializer})
    @action(detail=True, methods=["post"])
    def cancelar(self, request, pk=None):
        orden = cancelar_orden(self.get_object())
        return Response(self.get_serializer(orden).data)

    @extend_schema(responses={200: OrdenSerializer(many=True)})
    @action(detail=False, methods=["get"], url_path="mis-ordenes")
    def mis_ordenes(self, request):
        consulta = self.get_queryset().filter(usuario=request.user)
        pagina = self.paginate_queryset(consulta)
        if pagina is not None:
            return self.get_paginated_response(self.get_serializer(pagina, many=True).data)
        return Response(self.get_serializer(consulta, many=True).data)


@extend_schema(tags=["E-commerce - Reseñas"])
class ResenaViewSet(viewsets.ModelViewSet):
    """Reseñas públicas de lectura y creación solo para compradores verificados."""

    serializer_class = ResenaSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["producto", "calificacion"]
    search_fields = ["titulo", "comentario"]
    ordering_fields = ["calificacion", "fecha_creacion"]
    throttle_classes = [AnonEcommerceThrottle, UsuarioEcommerceThrottle, BurstThrottle]

    def get_queryset(self):
        return Resena.objects.select_related("usuario", "producto").all()

    def get_permissions(self):
        if self.action == "create":
            return [IsAuthenticated(), EsCompradorVerificado()]
        if self.action in ("update", "partial_update", "destroy"):
            return [IsAuthenticated(), EsOwnerOrReadOnly()]
        return [AllowAny()]

    def create(self, request, *args, **kwargs):
        producto_id = request.data.get("producto_id") or request.data.get("producto")
        if Resena.objects.filter(usuario=request.user, producto_id=producto_id).exists():
            return Response(
                {"detail": "Ya existe una reseña suya para este producto."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        serializer.save(usuario=self.request.user)
