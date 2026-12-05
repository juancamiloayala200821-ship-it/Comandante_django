from django.conf import settings
from django.db import models

from catalogo.models import Producto


class Venta(models.Model):
    invoice_number = models.CharField(max_length=255, unique=True, db_column='numero_factura')
    empleado = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name='ventas_realizadas', db_column='empleado_id')
    cliente = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                related_name='compras', db_column='cliente_id')
    sale_date = models.DateField(db_column='fecha_venta')
    sale_time = models.TimeField(db_column='hora_venta')
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0, db_column='subtotal')
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0, db_column='total')
    payment_method = models.CharField(max_length=255, blank=True, null=True, db_column='metodo_pago')
    status = models.CharField(max_length=50, default='completada', db_column='estado')
    created_at = models.DateTimeField(auto_now_add=True, db_column='creado_en')
    updated_at = models.DateTimeField(auto_now=True, db_column='actualizado_en')

    class Meta:
        db_table = 'ventas'
        ordering = ['-id']


class DetalleVenta(models.Model):
    venta = models.ForeignKey(Venta, on_delete=models.CASCADE, related_name='detalles', db_column='venta_id')
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT, db_column='producto_id')
    quantity = models.PositiveIntegerField(db_column='cantidad')
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, db_column='precio_unitario')
    total = models.DecimalField(max_digits=12, decimal_places=2, db_column='total')
    created_at = models.DateTimeField(auto_now_add=True, db_column='creado_en')
    updated_at = models.DateTimeField(auto_now=True, db_column='actualizado_en')

    class Meta:
        db_table = 'detalle_ventas'


class Carrito(models.Model):
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, db_column='usuario_id')
    status = models.CharField(max_length=50, default='activo', db_column='estado')
    created_at = models.DateTimeField(auto_now_add=True, db_column='creado_en')
    updated_at = models.DateTimeField(auto_now=True, db_column='actualizado_en')

    class Meta:
        db_table = 'carritos'


class ItemCarrito(models.Model):
    carrito = models.ForeignKey(Carrito, on_delete=models.CASCADE, related_name='items', db_column='carrito_id')
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE, db_column='producto_id')
    quantity = models.PositiveIntegerField(default=1, db_column='cantidad')
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, db_column='precio_unitario')
    created_at = models.DateTimeField(auto_now_add=True, db_column='creado_en')
    updated_at = models.DateTimeField(auto_now=True, db_column='actualizado_en')

    class Meta:
        db_table = 'items_carrito'

    @property
    def subtotal(self):
        return self.unit_price * self.quantity
