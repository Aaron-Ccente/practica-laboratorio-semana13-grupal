import django_filters

from .models import Libro, Prestamo


class LibroFilter(django_filters.FilterSet):
    """Filtros exactos y rangos solicitados en RF1 (Caso 1)."""

    categoria = django_filters.CharFilter(field_name="categoria__slug", lookup_expr="exact")
    anio__gte = django_filters.NumberFilter(field_name="anio", lookup_expr="gte")
    anio__lte = django_filters.NumberFilter(field_name="anio", lookup_expr="lte")
    disponible = django_filters.BooleanFilter(method="filtrar_disponible")

    class Meta:
        model = Libro
        fields = ["categoria", "anio__gte", "anio__lte", "disponible",
                  "autor", "editorial", "stock"]

    def filtrar_disponible(self, queryset, name, valor):
        return queryset.filter(stock__gt=0) if valor else queryset.filter(stock=0)
