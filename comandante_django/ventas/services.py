from datetime import date, datetime

from django.db import transaction

from catalogo.models import HistorialProducto, Producto

from .models import DetalleVenta, Venta


def registrar_venta(empleado, cliente, metodo, items):
    """Registra una venta completa: factura, detalle, descuento de stock e historial.

    items: lista de (producto_id, cantidad, precio_unitario).
    Todo ocurre en una transacción: si algo falla, no se guarda nada.
    Lanza ValueError con un mensaje legible.
    """
    if not items:
        raise ValueError('Debes agregar al menos un producto.')
    total = sum(precio * cant for _, cant, precio in items)
    if total <= 0:
        raise ValueError('El total de la venta no puede ser $0.')

    with transaction.atomic():
        ultimo = Venta.objects.order_by('-id').values_list('id', flat=True).first() or 0
        factura = f'FAC-{date.today():%Y%m%d}-{ultimo + 1}'
        ahora = datetime.now()
        hora = ahora.time().replace(microsecond=0)
        venta = Venta.objects.create(
            invoice_number=factura, empleado=empleado, cliente=cliente,
            sale_date=ahora.date(), sale_time=hora,
            subtotal=total, total=total, payment_method=metodo, status='completada',
        )
        quien = empleado.name if empleado else 'Sistema'
        for pid, cant, precio in items:
            try:
                producto = Producto.objects.select_for_update().get(pk=pid, is_active=True)
            except Producto.DoesNotExist:
                raise ValueError('Uno de los productos ya no está disponible.')
            if producto.stock < cant:
                raise ValueError(f'Stock insuficiente para: {producto.name}')
            antes = producto.stock
            producto.stock = antes - cant
            producto.save(update_fields=['stock', 'updated_at'])
            HistorialProducto.objects.create(
                producto=producto, empleado=empleado, event_type='venta',
                title=f'Venta #{factura}', description=f'Vendido por empleado: {quien}',
                quantity=cant, stock_before=antes, stock_after=producto.stock,
                event_date=ahora.date(), event_time=hora,
            )
            DetalleVenta.objects.create(venta=venta, producto=producto, quantity=cant,
                                        unit_price=precio, total=precio * cant)
    return venta
