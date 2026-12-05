from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('catalogo.urls')),
    path('', include('usuarios.urls')),
    path('', include('ventas.urls')),
    path('', include('servicios.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

try:                                    # API REST de productos, categorías, proveedores y ventas
    import rest_framework  # noqa: F401
    urlpatterns.append(path('api/', include('api.urls')))
except ImportError:
    pass
