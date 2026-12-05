from datetime import date, time

from django.contrib import messages
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from catalogo.models import Producto
from usuarios.decorators import rol_requerido
from usuarios.models import Usuario

from .models import PerfilEmpleado, Queja, Reembolso, SolicitudServicio

ESTADOS = ['pendiente', 'en_proceso', 'completado', 'cancelado']


# ---------------- cliente ----------------
@rol_requerido('client')
def solicitudes(request):
    return render(request, 'servicios/cliente.html', {
        'tecnicos': PerfilEmpleado.objects.select_related('usuario'),
        'solicitudes': SolicitudServicio.objects.filter(cliente=request.user).select_related('empleado'),
    })


@rol_requerido('client')
@require_POST
def crear(request):
    p = request.POST
    address = p.get('address', '').strip()
    description = p.get('description', '').strip()
    try:
        fecha = date.fromisoformat(p['preferred_date']) if p.get('preferred_date') else None
        hora = time.fromisoformat(p['preferred_time']) if p.get('preferred_time') else None
    except ValueError:
        messages.error(request, 'Fecha u hora inválida.')
        return redirect('solicitudes')
    if not address or not description:
        messages.error(request, 'La dirección y la descripción son obligatorias.')
        return redirect('solicitudes')

    empleado = None
    if p.get('employee_id'):
        empleado = Usuario.objects.filter(pk=p['employee_id'], rol__name='employee').first()

    SolicitudServicio.objects.create(
        cliente=request.user, empleado=empleado, address=address, description=description,
        preferred_date=fecha, preferred_time=hora, status='pendiente',
    )
    messages.success(request, 'Solicitud enviada correctamente.')
    return redirect('solicitudes')


@rol_requerido('client')
@require_POST
def calificar(request):
    try:
        rating = int(request.POST.get('rating'))
    except (TypeError, ValueError):
        rating = 0
    s = SolicitudServicio.objects.filter(pk=request.POST.get('id'), cliente=request.user,
                                         status='completado', rating__isnull=True).first()
    if not s or not 1 <= rating <= 5:
        messages.error(request, 'No se pudo registrar la calificación.')
    else:
        s.rating = rating
        s.save(update_fields=['rating', 'updated_at'])
        messages.success(request, '¡Gracias por tu calificación!')
    return redirect('solicitudes')


# ---------------- admin / empleado ----------------
@rol_requerido('admin', 'employee')
def gestion(request):
    return render(request, 'servicios/admin.html', {
        'requests': SolicitudServicio.objects.select_related('cliente', 'empleado'),
    })


@rol_requerido('admin', 'employee')
@require_POST
def estado(request):
    status = request.POST.get('status')
    if status in ESTADOS:
        SolicitudServicio.objects.filter(pk=request.POST.get('id')).update(status=status)
        messages.success(request, 'Estado actualizado.')
    else:
        messages.error(request, 'Estado inválido.')
    return redirect('solicitudes_gestion')


# ================= quejas / PQRS =================
TIPOS_QUEJA = ['queja', 'sugerencia', 'felicitacion']


@rol_requerido('client')
def quejas(request):
    return render(request, 'servicios/quejas_cliente.html', {
        'products': Producto.objects.filter(is_active=True).order_by('name'),
        'complaints': Queja.objects.filter(cliente=request.user).select_related('producto'),
    })


@rol_requerido('client')
@require_POST
def queja_crear(request):
    p = request.POST
    tipo, asunto, mensaje = p.get('complaint_type'), p.get('subject', '').strip(), p.get('message', '').strip()
    if tipo not in TIPOS_QUEJA or not asunto or not mensaje:
        messages.error(request, 'Completa el tipo, el asunto y la descripción.')
        return redirect('quejas')
    producto = Producto.objects.filter(pk=p['product_id']).first() if p.get('product_id') else None
    Queja.objects.create(cliente=request.user, producto=producto, complaint_type=tipo,
                         subject=asunto, message=mensaje, status='pendiente')
    messages.success(request, 'Tu mensaje fue enviado correctamente.')
    return redirect('quejas')


@rol_requerido('admin')
def quejas_gestion(request):
    return render(request, 'servicios/quejas_admin.html', {
        'complaints': Queja.objects.select_related('cliente', 'producto'),
    })


@rol_requerido('admin')
@require_POST
def queja_responder(request):
    answer = request.POST.get('answer', '').strip()
    if not answer:
        messages.error(request, 'Escribe una respuesta.')
    else:
        Queja.objects.filter(pk=request.POST.get('id')).update(
            answer=answer, status='respondida', answered_at=timezone.now(),
            empleado=request.user)
        messages.success(request, 'Respuesta enviada.')
    return redirect('quejas_gestion')


# ================= reembolsos / devoluciones =================
CONDICIONES = ['mal_estado', 'defectuoso', 'no_corresponde', 'otro']


@rol_requerido('client')
def reembolsos(request):
    return render(request, 'servicios/reembolsos_cliente.html', {
        'products': Producto.objects.filter(is_active=True).order_by('name'),
        'refunds': Reembolso.objects.filter(cliente=request.user).select_related('producto'),
    })


@rol_requerido('client')
@require_POST
def reembolso_crear(request):
    p = request.POST
    producto = Producto.objects.filter(pk=p.get('product_id')).first() if p.get('product_id') else None
    condicion, motivo = p.get('product_condition'), p.get('reason', '').strip()
    if not producto or condicion not in CONDICIONES or not motivo:
        messages.error(request, 'Selecciona el producto, la condición y escribe el motivo.')
        return redirect('reembolsos')
    Reembolso.objects.create(cliente=request.user, producto=producto, quantity=1,
                             product_condition=condicion, reason=motivo, status='pendiente')
    messages.success(request, 'Solicitud de devolución enviada.')
    return redirect('reembolsos')


@rol_requerido('admin')
def reembolsos_gestion(request):
    return render(request, 'servicios/reembolsos_admin.html', {
        'refunds': Reembolso.objects.select_related('cliente', 'producto'),
    })


@rol_requerido('admin')
@require_POST
def reembolso_resolver(request):
    status = request.POST.get('status')
    if status not in ('aprobado', 'rechazado'):
        messages.error(request, 'Estado inválido.')
    else:
        Reembolso.objects.filter(pk=request.POST.get('id')).update(
            status=status, answer=request.POST.get('answer', '').strip() or None,
            resolved_at=timezone.now(), empleado=request.user)
        messages.success(request, 'Devolución resuelta.')
    return redirect('reembolsos_gestion')


@rol_requerido('admin')
def quejas_reporte(request):
    return render(request, 'servicios/quejas_reporte_pdf.html', {
        'complaints': Queja.objects.select_related('cliente', 'producto')})


@rol_requerido('admin')
def reembolsos_reporte(request):
    return render(request, 'servicios/reembolsos_reporte_pdf.html', {
        'refunds': Reembolso.objects.select_related('cliente', 'producto')})
