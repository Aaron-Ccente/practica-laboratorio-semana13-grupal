import django_filters

from .models import Producto


class ProductoFilter(django_filters.FilterSet):
    """Filtros exactos y por rangos del catálogo (RF1 - Caso 2)."""

    categoria = django_filters.CharFilter(field_name="categoria__slug", lookup_expr="exact")
    marca = django_filters.CharFilter(field_name="marca", lookup_expr="iexact")
    precio_min = django_filters.NumberFilter(field_name="precio", lookup_expr="gte")
    precio_max = django_filters.NumberFilter(field_name="precio", lookup_expr="lte")
    disponible = django_filters.BooleanFilter(method="filtrar_disponible")

    class Meta:
        model = Producto
        fields = ["categoria", "marca", "precio_min", "precio_max", "disponible",
                  "vendedor", "descuento_porcentaje"]

    def filtrar_disponible(self, queryset, name, valor):
        return queryset.filter(stock__gt=0) if valor else queryset.filter(stock=0)
