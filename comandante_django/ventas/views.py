from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.db import transaction
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from catalogo.models import Producto
from usuarios.decorators import rol_requerido
from usuarios.models import Usuario

from servicios.models import SolicitudServicio

from .models import Carrito, ItemCarrito, Venta
from .notificaciones import avisar_factura
from .qr import qr_svg
from .services import registrar_venta

PAGOS = ['Efectivo', 'Tarjeta', 'Transferencia', 'Nequi']


# ---------------- ventas (admin / empleado) ----------------
def _ventas_filtradas(request):
    """Aplica los filtros de la URL (fechaInicio, fechaFin, empleadoId, status)."""
    g = request.GET
    ventas = Venta.objects.select_related('empleado', 'cliente')
    if request.user.es_empleado:          # el empleado solo ve sus ventas
        ventas = ventas.filter(empleado=request.user)
    for campo, lookup in (('fechaInicio', 'sale_date__gte'), ('fechaFin', 'sale_date__lte')):
        try:
            if g.get(campo):
                ventas = ventas.filter(**{lookup: date.fromisoformat(g[campo])})
        except ValueError:
            pass
    if g.get('empleadoId', '').isdigit() and request.user.es_admin:
        ventas = ventas.filter(empleado_id=int(g['empleadoId']))
    if g.get('status') in ('completada', 'anulada'):
        ventas = ventas.filter(status=g['status'])
    return ventas


@rol_requerido('admin', 'employee')
def lista(request):
    return render(request, 'ventas/lista.html', {
        'ventas': _ventas_filtradas(request),
        'empleados': Usuario.objects.filter(rol__name__in=['admin', 'employee']).order_by('name'),
        'f': request.GET,
        'query': request.GET.urlencode(),
    })


@rol_requerido('admin', 'employee')
def reporte_pdf(request):
    ventas = _ventas_filtradas(request)
    return render(request, 'ventas/reporte_pdf.html', {
        'ventas': ventas, 'total': ventas.aggregate(t=Sum('total'))['t'] or 0, 'f': request.GET,
    })


@rol_requerido('admin', 'employee')
def nueva(request):
    productos = Producto.objects.filter(is_active=True, stock__gt=0).order_by('name')
    clientes = Usuario.objects.filter(rol__name='client').order_by('name')
    return render(request, 'ventas/nueva.html', {'productos': productos, 'clientes': clientes})


@rol_requerido('admin', 'employee')
@require_POST
def registrar(request):
    p = request.POST
    metodo = p.get('payment_method', 'Efectivo')
    cliente_id = p.get('client_id') or None
    try:
        if metodo not in PAGOS:
            raise ValueError('Método de pago inválido.')
        items = []
        for pid, cant, precio in zip(p.getlist('product_id'), p.getlist('quantity'), p.getlist('unit_price')):
            cant, precio = int(cant), Decimal(precio)
            if cant < 1 or precio < 0:
                raise ValueError('Cantidad o precio inválido.')
            items.append((int(pid), cant, precio))
        cliente = Usuario.objects.filter(pk=cliente_id, rol__name='client').first() if cliente_id else None
        venta = registrar_venta(request.user, cliente, metodo, items)
        avisar_factura(venta)
    except (ValueError, InvalidOperation) as e:
        texto = str(e)
        messages.error(request, texto if 'literal' not in texto and 'decimal' not in texto.lower() else 'Datos de la venta inválidos.')
        return redirect('venta_nueva')

    messages.success(request, f'Venta registrada: {venta.invoice_number}')
    return redirect('ventas_lista')


@rol_requerido('admin', 'employee')
def factura(request, pk):
    venta = get_object_or_404(Venta.objects.select_related('empleado', 'cliente'), pk=pk)
    if request.user.es_empleado and venta.empleado_id != request.user.id:
        return redirect('ventas_lista')
    datos_qr = (f'FACTURA {venta.invoice_number} | {venta.sale_date:%Y-%m-%d} {venta.sale_time:%H:%M} | '
                f'TOTAL ${venta.total:.0f} COP | Ferreteria El Comandante')
    return render(request, 'ventas/factura.html', {
        'venta': venta, 'detalles': venta.detalles.select_related('producto'), 'qr': qr_svg(datos_qr)})


@rol_requerido('admin', 'employee')
def reporte_dia(request):
    hoy = date.today()
    ventas = Venta.objects.filter(empleado=request.user, sale_date=hoy).select_related('cliente').order_by('sale_time')
    total = ventas.aggregate(t=Sum('total'))['t'] or 0
    return render(request, 'ventas/reporte_dia.html', {
        'empleado': request.user.name, 'fecha': hoy, 'ventas': ventas, 'total': total,
        'generado': datetime.now(),
    })


# ---------------- carrito y compras (cliente) ----------------
def _carrito_activo(usuario):
    carrito, _ = Carrito.objects.get_or_create(usuario=usuario, status='activo')
    return carrito


@rol_requerido('client')
def carrito(request):
    items = _carrito_activo(request.user).items.select_related('producto')
    total = sum(i.unit_price * i.quantity for i in items)
    return render(request, 'ventas/carrito.html', {'items': items, 'total': total})


@rol_requerido('client')
@require_POST
def carrito_agregar(request):
    try:
        cantidad = int(request.POST.get('quantity', 1))
        producto = Producto.objects.get(pk=request.POST.get('product_id'), is_active=True)
        if cantidad < 1:
            raise ValueError
    except (ValueError, Producto.DoesNotExist):
        messages.error(request, 'Producto o cantidad inválidos.')
        return redirect('catalogo')

    carrito = _carrito_activo(request.user)
    item = carrito.items.filter(producto=producto).first()
    if (item.quantity if item else 0) + cantidad > producto.stock:
        messages.error(request, f'Solo hay {producto.stock} unidades de "{producto.name}".')
        return redirect('producto_detalle', pk=producto.pk)
    if item:
        item.quantity += cantidad
        item.save()
    else:
        ItemCarrito.objects.create(carrito=carrito, producto=producto, quantity=cantidad,
                                   unit_price=producto.sale_price)
    messages.success(request, 'Producto agregado al carrito.')
    return redirect('carrito')


@rol_requerido('client')
@require_POST
def carrito_eliminar(request):
    _carrito_activo(request.user).items.filter(pk=request.POST.get('item_id')).delete()
    return redirect('carrito')


@rol_requerido('client')
@require_POST
def carrito_comprar(request):
    carrito = _carrito_activo(request.user)
    items = list(carrito.items.all())
    try:
        with transaction.atomic():
            if not items:
                raise ValueError('Tu carrito está vacío.')
            venta = registrar_venta(None, request.user, 'En línea',
                                    [(i.producto_id, i.quantity, i.unit_price) for i in items])
            carrito.items.all().delete()
            carrito.status = 'completado'
            carrito.save()
            avisar_factura(venta)
    except ValueError as e:
        messages.error(request, str(e))
        return redirect('carrito')
    messages.success(request, f'¡Compra realizada! Factura: {venta.invoice_number}')
    return redirect('mis_compras')


@rol_requerido('client')
def mis_compras(request):
    compras = Venta.objects.filter(cliente=request.user).prefetch_related('detalles__producto')
    return render(request, 'ventas/compras.html', {'compras': compras})


@rol_requerido('client')
def panel_cliente(request):
    compras = Venta.objects.filter(cliente=request.user)
    return render(request, 'ventas/panel_cliente.html', {
        'total_compras': compras.count(),
        'compras_recientes': compras[:3],
        'solicitudes_activas': SolicitudServicio.objects.filter(cliente=request.user)
                               .exclude(status__in=['completado', 'cancelado']).count(),
        'items_carrito': _carrito_activo(request.user).items.count(),
    })
