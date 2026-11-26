from rest_framework.pagination import LimitOffsetPagination, PageNumberPagination


class CatalogoPagination(PageNumberPagination):
    """Catálogo de la biblioteca: 20 elementos por página."""

    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100


class ProductosPagination(PageNumberPagination):
    """Catálogo de TecnoMarket: 24 productos por página."""

    page_size = 24
    page_size_query_param = "page_size"
    max_page_size = 100


class OrdenesPagination(LimitOffsetPagination):
    """Órdenes: paginación por límite y desplazamiento (50 por página)."""

    default_limit = 50
    max_limit = 100
