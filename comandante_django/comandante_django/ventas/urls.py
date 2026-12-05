from django.urls import path

from . import views

urlpatterns = [
    path('ventas/', views.lista, name='ventas_lista'),
    path('ventas/reporte-pdf/', views.reporte_pdf, name='ventas_reporte_pdf'),
    path('ventas/nueva/', views.nueva, name='venta_nueva'),
    path('ventas/registrar/', views.registrar, name='venta_registrar'),
    path('ventas/reporte-dia/', views.reporte_dia, name='reporte_dia'),
    path('ventas/<int:pk>/factura/', views.factura, name='venta_factura'),

    path('carrito/', views.carrito, name='carrito'),
    path('carrito/agregar/', views.carrito_agregar, name='carrito_agregar'),
    path('carrito/eliminar/', views.carrito_eliminar, name='carrito_eliminar'),
    path('carrito/comprar/', views.carrito_comprar, name='carrito_comprar'),
    path('mis-compras/', views.mis_compras, name='mis_compras'),
    path('panel/', views.panel_cliente, name='panel_cliente'),
]
