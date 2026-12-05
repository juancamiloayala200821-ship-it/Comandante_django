from django.urls import path

from . import views

urlpatterns = [
    # público
    path('', views.inicio, name='inicio'),
    path('inicio/', views.inicio),
    path('productos/', views.catalogo, name='catalogo'),
    path('producto/<int:pk>/', views.detalle_producto, name='producto_detalle'),
    path('api/clima/', views.api_clima, name='api_clima'),
    path('api/dolar/', views.api_dolar, name='api_dolar'),
    path('servicios/', views.servicios, name='servicios'),
    path('nosotros/', views.nosotros, name='nosotros'),
    path('contacto/', views.contacto, name='contacto'),

    # panel
    path('admin-panel/', views.panel, name='panel'),

    # categorías
    path('categorias/', views.categorias_lista, name='categorias_lista'),
    path('categorias/nueva/', views.categoria_form, name='categoria_nueva'),
    path('categorias/editar/<int:pk>/', views.categoria_form, name='categoria_editar'),
    path('categorias/eliminar/<int:pk>/', views.categoria_eliminar, name='categoria_eliminar'),

    # proveedores
    path('proveedores/', views.proveedores_lista, name='proveedores_lista'),
    path('proveedores/nuevo/', views.proveedor_form, name='proveedor_nuevo'),
    path('proveedores/editar/<int:pk>/', views.proveedor_form, name='proveedor_editar'),
    path('proveedores/eliminar/<int:pk>/', views.proveedor_eliminar, name='proveedor_eliminar'),

    # productos (gestión)
    path('gestion/productos/', views.productos_lista, name='productos_lista'),
    path('gestion/productos/nuevo/', views.producto_form, name='producto_nuevo'),
    path('gestion/productos/editar/<int:pk>/', views.producto_form, name='producto_editar'),
    path('gestion/productos/eliminar/<int:pk>/', views.producto_eliminar, name='producto_eliminar'),

    # inventario
    path('gestion/inventario/', views.inventario, name='inventario'),
    path('gestion/inventario/movimiento/', views.movimiento, name='inventario_movimiento'),
    path('gestion/productos/<int:pk>/historial/', views.historial, name='producto_historial'),
    path('gestion/productos/reporte-pdf/', views.reporte_productos, name='productos_reporte_pdf'),
    path('gestion/productos/<int:pk>/historial-pdf/', views.historial_pdf, name='historial_pdf'),
]
