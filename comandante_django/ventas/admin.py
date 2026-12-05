from django.contrib import admin

from .models import Venta, DetalleVenta, Carrito, ItemCarrito

admin.site.register(Venta)
admin.site.register(DetalleVenta)
admin.site.register(Carrito)
admin.site.register(ItemCarrito)
