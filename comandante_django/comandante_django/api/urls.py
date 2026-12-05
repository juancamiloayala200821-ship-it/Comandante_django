from rest_framework.permissions import AllowAny
from rest_framework.routers import APIRootView, DefaultRouter

from .views import CategoriaViewSet, ProductoViewSet, ProveedorViewSet, VentaViewSet


class RaizAPI(APIRootView):
    """Lista de recursos de la API de Ferretería El Comandante."""
    permission_classes = [AllowAny]       # la portada de la API la puede ver cualquiera


class RouterAPI(DefaultRouter):
    APIRootView = RaizAPI


router = RouterAPI()
router.register('productos', ProductoViewSet, basename='api-producto')
router.register('categorias', CategoriaViewSet, basename='api-categoria')
router.register('proveedores', ProveedorViewSet, basename='api-proveedor')
router.register('ventas', VentaViewSet, basename='api-venta')

urlpatterns = router.urls
