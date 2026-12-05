import uuid
from datetime import date, datetime
from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.db import transaction
from django.db.models import F, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from usuarios.decorators import rol_requerido
from usuarios.models import Usuario
from ventas.models import DetalleVenta, Venta

from . import externos
from .forms import CategoriaForm, ProductoForm, ProveedorForm
from .models import Categoria, HistorialProducto, Producto, Proveedor

EXT_PERMITIDAS = {'.jpg', '.jpeg', '.png', '.webp', '.gif'}
MAX_FOTO = 5 * 1024 * 1024


# ---------------- público ----------------
@never_cache
def inicio(request):
    productos = Producto.objects.filter(is_active=True).order_by('-id')[:8]
    stock_bajo = list(Producto.objects.filter(is_active=True, stock__lte=F('min_stock')))
    return render(request, 'home/index.html', {'productos': productos, 'stock_bajo': stock_bajo})


@never_cache
def catalogo(request):
    productos = Producto.objects.filter(is_active=True).select_related('categoria')
    return render(request, 'productos/catalogo.html', {'productos': productos})


@never_cache
def detalle_producto(request, pk):
    producto = get_object_or_404(Producto.objects.select_related('categoria', 'proveedor'), pk=pk, is_active=True)
    return render(request, 'producto/detalle.html', {'producto': producto})


@require_GET
def api_clima(request):
    datos = externos.obtener_clima()
    if datos is None:
        return JsonResponse({'error': 'No se pudo consultar el clima en este momento.'}, status=503)
    return JsonResponse(datos)


@require_GET
def api_dolar(request):
    datos = externos.obtener_dolar()
    if datos is None:
        return JsonResponse({'error': 'No se pudo consultar el dólar en este momento.'}, status=503)
    return JsonResponse(datos)


@never_cache
def servicios(request):
    return render(request, 'public/servicios.html')


@never_cache
def nosotros(request):
    return render(request, 'public/nosotros.html')


@never_cache
def contacto(request):
    return render(request, 'public/contacto.html')


# ---------------- panel ----------------
@rol_requerido('admin', 'employee')
def panel(request):
    stock_bajo = Producto.objects.filter(is_active=True, stock__lte=F('min_stock')).order_by('stock')
    ctx = {
        'total_productos': Producto.objects.filter(is_active=True).count(),
        'stock_bajo': stock_bajo[:5],
        'total_stock_bajo': stock_bajo.count(),
        'total_clientes': Usuario.objects.filter(rol__name='client').count(),
    }
    if request.user.es_admin:             # las cifras de ventas son solo para el admin
        hoy = date.today()
        ventas_mes = Venta.objects.filter(sale_date__year=hoy.year, sale_date__month=hoy.month)
        ctx['total_ventas_mes'] = ventas_mes.aggregate(t=Sum('total'))['t'] or 0
        ctx['cantidad_ventas_mes'] = ventas_mes.count()
        ctx['top_productos'] = (DetalleVenta.objects.values('producto__name')
                                .annotate(unidades=Sum('quantity')).order_by('-unidades')[:5])
    return render(request, 'dashboard/admin.html', ctx)


# ---------------- categorías ----------------
@rol_requerido('admin')
def categorias_lista(request):
    return render(request, 'categorias/lista.html', {'categorias': Categoria.objects.all().order_by('name')})


@rol_requerido('admin')
def categoria_form(request, pk=None):
    instancia = get_object_or_404(Categoria, pk=pk) if pk else None
    form = CategoriaForm(request.POST or None, instance=instancia)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Categoría guardada correctamente.')
        return redirect('categorias_lista')
    return render(request, 'categorias/formulario.html', {'form': form, 'objeto': instancia})


@rol_requerido('admin')
@require_POST
def categoria_eliminar(request, pk):
    Categoria.objects.filter(pk=pk).update(is_active=False)
    messages.success(request, 'Categoría desactivada.')
    return redirect('categorias_lista')


# ---------------- proveedores ----------------
@rol_requerido('admin')
def proveedores_lista(request):
    return render(request, 'proveedores/lista.html', {'proveedores': Proveedor.objects.all().order_by('name')})


@rol_requerido('admin')
def proveedor_form(request, pk=None):
    instancia = get_object_or_404(Proveedor, pk=pk) if pk else None
    form = ProveedorForm(request.POST or None, instance=instancia)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Proveedor guardado correctamente.')
        return redirect('proveedores_lista')
    return render(request, 'proveedores/formulario.html', {'form': form, 'objeto': instancia})


@rol_requerido('admin')
@require_POST
def proveedor_eliminar(request, pk):
    Proveedor.objects.filter(pk=pk).update(is_active=False)
    messages.success(request, 'Proveedor desactivado.')
    return redirect('proveedores_lista')


# ---------------- productos (admin y empleado) ----------------
@rol_requerido('admin', 'employee')
def productos_lista(request):
    productos = Producto.objects.select_related('categoria').order_by('name')
    return render(request, 'productos/lista.html', {'productos': productos})


def _guardar_foto(archivo):
    """Valida y guarda la imagen en uploads/productos/. Devuelve (ruta, error)."""
    ext = Path(archivo.name).suffix.lower()
    if ext not in EXT_PERMITIDAS:
        return None, 'La imagen debe ser JPG, PNG, WEBP o GIF.'
    if archivo.size > MAX_FOTO:
        return None, 'La imagen supera los 5 MB.'
    carpeta = Path(settings.MEDIA_ROOT) / 'productos'
    carpeta.mkdir(parents=True, exist_ok=True)
    nombre = f'{uuid.uuid4().hex}{ext}'
    with open(carpeta / nombre, 'wb') as destino:
        for trozo in archivo.chunks():
            destino.write(trozo)
    return f'productos/{nombre}', None


@rol_requerido('admin', 'employee')
def producto_form(request, pk=None):
    instancia = get_object_or_404(Producto, pk=pk) if pk else None
    form = ProductoForm(request.POST or None, instance=instancia)
    if request.method == 'POST' and form.is_valid():
        producto = form.save(commit=False)
        archivo = request.FILES.get('photoFile')
        if archivo:
            ruta, error = _guardar_foto(archivo)
            if error:
                messages.error(request, error)
                return render(request, 'productos/formulario.html', {'form': form, 'objeto': instancia})
            producto.photo = ruta
        producto.save()
        messages.success(request, 'Producto guardado correctamente.')
        return redirect('productos_lista')
    return render(request, 'productos/formulario.html', {'form': form, 'objeto': instancia})


@rol_requerido('admin', 'employee')
@require_POST
def producto_eliminar(request, pk):
    Producto.objects.filter(pk=pk).update(is_active=False)
    messages.success(request, 'Producto desactivado.')
    return redirect('productos_lista')


# ---------------- inventario (admin y empleado) ----------------
@rol_requerido('admin', 'employee')
def inventario(request):
    productos = Producto.objects.select_related('categoria', 'proveedor').order_by('name')
    return render(request, 'productos/inventario.html', {
        'products': productos,
        'low_stock': [p for p in productos if p.is_active and p.stock <= p.min_stock],
    })


@rol_requerido('admin', 'employee')
@require_POST
def movimiento(request):
    tipo = request.POST.get('movement_type')
    descripcion = request.POST.get('description', '').strip() or None
    try:
        cantidad = int(request.POST.get('quantity'))
        if cantidad < 1 or tipo not in ('entrada', 'salida'):
            raise ValueError('Datos del movimiento inválidos.')
        with transaction.atomic():
            producto = Producto.objects.select_for_update().get(pk=request.POST.get('product_id'))
            antes = producto.stock
            if tipo == 'salida' and antes < cantidad:
                raise ValueError('No hay suficiente stock para esta salida.')
            producto.stock = antes + cantidad if tipo == 'entrada' else antes - cantidad
            producto.save(update_fields=['stock', 'updated_at'])
            ahora = datetime.now()
            HistorialProducto.objects.create(
                producto=producto, empleado=request.user, event_type=tipo,
                title=f'Movimiento de inventario: {tipo}', description=descripcion,
                quantity=cantidad, stock_before=antes, stock_after=producto.stock,
                event_date=ahora.date(), event_time=ahora.time().replace(microsecond=0),
            )
    except Producto.DoesNotExist:
        messages.error(request, 'Producto no encontrado.')
    except (TypeError, ValueError) as e:
        messages.error(request, str(e) if 'literal' not in str(e) and 'int()' not in str(e) else 'Cantidad inválida.')
    else:
        messages.success(request, 'Movimiento registrado correctamente.')
    return redirect('inventario')


@rol_requerido('admin', 'employee')
def historial(request, pk):
    producto = get_object_or_404(Producto, pk=pk)
    registros = producto.historial.select_related('empleado').order_by('-event_date', '-event_time', '-id')
    return render(request, 'productos/historial.html', {'producto': producto, 'historiales': registros})


@rol_requerido('admin', 'employee')
def reporte_productos(request):
    return render(request, 'productos/reporte_pdf.html', {
        'productos': Producto.objects.select_related('categoria', 'proveedor').order_by('name')})


@rol_requerido('admin', 'employee')
def historial_pdf(request, pk):
    producto = get_object_or_404(Producto, pk=pk)
    registros = producto.historial.select_related('empleado').order_by('-event_date', '-event_time', '-id')
    return render(request, 'productos/historial_pdf.html', {'producto': producto, 'historiales': registros})
