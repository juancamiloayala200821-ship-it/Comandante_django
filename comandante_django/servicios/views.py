from datetime import date, time

from django.contrib import messages
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from catalogo.models import Producto
from usuarios.decorators import rol_requerido
from usuarios.models import Rol, Usuario
from usuarios.validaciones import validar_datos_personales

from .models import PerfilEmpleado, Queja, Reembolso, SolicitudServicio

ESTADOS = ['pendiente', 'en_proceso', 'completado', 'cancelado']


def sincronizar_perfiles():
    """Crea el perfil de técnico a todo empleado que aún no lo tenga (así siempre aparecen en la lista)."""
    sin_perfil = Usuario.objects.filter(rol__name='employee', perfil__isnull=True)
    PerfilEmpleado.objects.bulk_create([PerfilEmpleado(usuario=u) for u in sin_perfil])


def tecnicos_activos():
    """Perfiles de empleados habilitados (cuenta activa)."""
    sincronizar_perfiles()
    return (PerfilEmpleado.objects.select_related('usuario')
            .filter(usuario__rol__name='employee', usuario__is_active=True).order_by('usuario__name'))


# ---------------- cliente ----------------
@rol_requerido('client')
def solicitudes(request):
    return render(request, 'servicios/cliente.html', {
        'tecnicos': tecnicos_activos(),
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
        'tecnicos': tecnicos_activos(),
    })


@rol_requerido('admin')
@require_POST
def asignar(request):
    """El administrador asigna (o quita) el técnico de una solicitud."""
    emp_id = request.POST.get('employee_id')
    empleado = None
    if emp_id:
        empleado = Usuario.objects.filter(pk=emp_id, rol__name='employee', is_active=True).first()
        if not empleado:
            messages.error(request, 'Técnico no válido.')
            return redirect('solicitudes_gestion')
    SolicitudServicio.objects.filter(pk=request.POST.get('id')).update(empleado=empleado)
    messages.success(request, 'Técnico asignado.' if empleado else 'Se quitó el técnico asignado.')
    return redirect('solicitudes_gestion')


# ---------------- técnicos (solo administrador) ----------------
@rol_requerido('admin')
def tecnicos_gestion(request):
    sincronizar_perfiles()
    return render(request, 'servicios/tecnicos.html', {
        'tecnicos': PerfilEmpleado.objects.select_related('usuario').filter(usuario__rol__name='employee')
                    .order_by('usuario__name'),
        'candidatos': Usuario.objects.filter(rol__name='client', is_active=True).order_by('name'),
    })


def _num(valor, defecto=0):
    try:
        return max(int(valor), 0)
    except (TypeError, ValueError):
        return defecto


def _aplicar_datos_perfil(perfil, p):
    perfil.specialty = p.get('specialty', '').strip() or None
    perfil.personal_description = p.get('personal_description', '').strip() or None
    perfil.experience_years = _num(p.get('experience_years'))
    perfil.is_available = p.get('is_available') == 'on'
    perfil.save()


@rol_requerido('admin')
@require_POST
def tecnico_crear(request):
    """Crea un técnico nuevo (usuario + perfil) o convierte a empleado a un usuario existente."""
    p = request.POST
    rol, _ = Rol.objects.get_or_create(name='employee', defaults={'display_name': 'Empleado'})

    if p.get('usuario_existente'):                       # convertir una cuenta que ya existe
        usuario = Usuario.objects.filter(pk=p['usuario_existente'], rol__name='client').first()
        if not usuario:
            messages.error(request, 'Usuario no válido.')
            return redirect('tecnicos_gestion')
        usuario.rol = rol
        usuario.save(update_fields=['rol', 'updated_at'])
    else:                                                # crear una cuenta nueva
        datos, error = validar_datos_personales(p)
        password = p.get('password', '').strip()
        if not error and len(password) < 8:
            error = 'La contraseña debe tener mínimo 8 caracteres.'
        if error:
            messages.error(request, error)
            return redirect('tecnicos_gestion')
        usuario = Usuario.objects.create_user(password=password, rol=rol, **datos)

    perfil, _ = PerfilEmpleado.objects.get_or_create(usuario=usuario)
    _aplicar_datos_perfil(perfil, p)
    messages.success(request, f'{usuario.name} ya es técnico y aparece en el listado de servicios.')
    return redirect('tecnicos_gestion')


@rol_requerido('admin')
@require_POST
def tecnico_editar(request, pk):
    perfil = PerfilEmpleado.objects.filter(pk=pk, usuario__rol__name='employee').first()
    if not perfil:
        messages.error(request, 'Técnico no encontrado.')
    else:
        _aplicar_datos_perfil(perfil, request.POST)
        messages.success(request, f'Datos de {perfil.usuario.name} actualizados.')
    return redirect('tecnicos_gestion')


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
