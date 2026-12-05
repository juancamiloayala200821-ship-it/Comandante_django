from rest_framework import viewsets
from rest_framework.filters import OrderingFilter, SearchFilter

from catalogo.models import Categoria, Producto, Proveedor
from ventas.models import Venta
from ventas.views import _ventas_filtradas

from .permissions import (LecturaPublicaEscrituraAdmin, LecturaPublicaEscrituraStaff, SoloAdmin, SoloStaff,
                          es_staff, rol_de)
from .serializers import (CategoriaSerializer, ProductoPublicoSerializer, ProductoStaffSerializer,
                          ProveedorSerializer, VentaSerializer)


class DesactivarAlBorrarMixin:
    """DELETE no borra la fila: la deja inactiva (igual que en las pantallas del sistema)."""
    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=['is_active', 'updated_at'])


class ProductoViewSet(DesactivarAlBorrarMixin, viewsets.ModelViewSet):
    """Productos. Lectura pública (solo activos); crear/editar/borrar: admin y empleado."""
    permission_classes = [LecturaPublicaEscrituraStaff]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ['name', 'code', 'categoria__name']
    ordering_fields = ['name', 'sale_price', 'stock', 'id']

    def get_queryset(self):
        productos = Producto.objects.select_related('categoria', 'proveedor').order_by('name')
        if not es_staff(self.request.user):
            productos = productos.filter(is_active=True)
        categoria = self.request.query_params.get('categoria', '')
        if categoria.isdigit():
            productos = productos.filter(categoria_id=int(categoria))
        return productos

    def get_serializer_class(self):
        return ProductoStaffSerializer if es_staff(self.request.user) else ProductoPublicoSerializer


class CategoriaViewSet(DesactivarAlBorrarMixin, viewsets.ModelViewSet):
    """Categorías. Lectura pública (solo activas); crear/editar/borrar: solo admin."""
    permission_classes = [LecturaPublicaEscrituraAdmin]
    serializer_class = CategoriaSerializer

    def get_queryset(self):
        categorias = Categoria.objects.order_by('name')
        return categorias if rol_de(self.request.user) == 'admin' else categorias.filter(is_active=True)


class ProveedorViewSet(DesactivarAlBorrarMixin, viewsets.ModelViewSet):
    """Proveedores. Solo el administrador."""
    permission_classes = [SoloAdmin]
    serializer_class = ProveedorSerializer
    queryset = Proveedor.objects.order_by('name')


class VentaViewSet(viewsets.ReadOnlyModelViewSet):
    """Ventas (solo lectura). Admin ve todas; el empleado solo las suyas. Filtros: ?fechaInicio= ?fechaFin= ?status="""
    permission_classes = [SoloStaff]
    serializer_class = VentaSerializer

    def get_queryset(self):
        return _ventas_filtradas(self.request).prefetch_related('detalles__producto')
