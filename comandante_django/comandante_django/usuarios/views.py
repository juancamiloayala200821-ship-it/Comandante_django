import random
from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from .correo_util import en_segundo_plano, enviar_correo
from .decorators import rol_requerido
from .models import CodigoRecuperacion, Rol, Usuario
from .validaciones import validar_datos_personales

ROLES = {
    'client': 'Cliente',
    'employee': 'Empleado',
    'admin': 'Administrador',
}


@never_cache
def login_view(request):
    if request.user.is_authenticated:
        return redirect('inicio')

    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=email, password=password)
        if user is None:
            existente = Usuario.objects.filter(email=email.lower()).first()
            if existente and not existente.is_active and existente.check_password(password):
                messages.error(request, 'Tu cuenta está deshabilitada. Comunícate con el administrador.')
            else:
                messages.error(request, 'Correo o contraseña incorrectos.')
            return redirect('login')
        login(request, user)
        user.last_login_ip = request.META.get('REMOTE_ADDR')
        user.save(update_fields=['last_login_ip'])
        return redirect(request.GET.get('next') or 'inicio')

    return render(request, 'auth/login.html')


def logout_view(request):
    logout(request)
    messages.success(request, 'Sesión cerrada correctamente.')
    return redirect('login')


def registro(request):
    if request.method != 'POST':
        return render(request, 'auth/register.html')

    p = request.POST
    role = p.get('role', 'client')
    password = p.get('password', '').strip()
    confirm = p.get('password_confirm', '').strip()
    admin_code = p.get('admin_code', '').strip()

    datos, error = validar_datos_personales(p)
    if role not in ROLES:
        error = 'Seleccione un rol válido.'
    elif error:
        pass
    elif len(password) < 8:
        error = 'La contraseña debe tener mínimo 8 caracteres.'
    elif password != confirm:
        error = 'Las contraseñas no coinciden.'
    elif role == 'admin' and admin_code != settings.CODIGO_ADMIN:
        error = 'Código de administrador incorrecto.'

    if error:
        messages.error(request, error)
        return redirect('registro')

    rol, _ = Rol.objects.get_or_create(name=role, defaults={'display_name': ROLES[role]})
    Usuario.objects.create_user(password=password, rol=rol, **datos)
    messages.success(request, 'Cuenta creada correctamente. Ya puedes iniciar sesión.')
    return redirect('login')


def _enviar_codigo(email, code):
    """Envía el código por correo (Gmail). Sin credenciales, lo muestra en la consola."""
    texto = (
        f'Hola,\n\nTu código para recuperar la contraseña es: {code}\n\n'
        'Vence en 15 minutos. Si no lo pediste tú, ignora este mensaje.\n\n'
        'Ferretería El Comandante'
    )
    enviar_correo(email, 'Código para recuperar tu contraseña', texto)


def recuperar(request):
    paso = int(request.GET.get('paso', 1))
    email = request.GET.get('email', '')

    if request.method == 'POST':
        paso = int(request.POST.get('paso', 1))
        email = request.POST.get('email', '').strip().lower()

        if paso == 1:
            if Usuario.objects.filter(email=email).exists():
                code = f'{random.SystemRandom().randrange(1_000_000):06d}'
                CodigoRecuperacion.objects.create(
                    email=email, code=code,
                    expires_at=timezone.now() + timedelta(minutes=15),
                )
                en_segundo_plano(_enviar_codigo, email, code)
            messages.success(request, 'Si el correo existe, te enviamos un código de 6 dígitos.')
            return redirect(f'/recuperar/?paso=2&email={email}')

        # paso 2
        code = request.POST.get('code', '').strip()
        password = request.POST.get('password', '').strip()
        confirm = request.POST.get('password_confirm', '').strip()
        destino = f'/recuperar/?paso=2&email={email}'

        if len(password) < 8 or password != confirm:
            messages.error(request, 'Las contraseñas no coinciden o tienen menos de 8 caracteres.')
            return redirect(destino)

        codigo = CodigoRecuperacion.objects.filter(email=email, code=code, used=False).order_by('-id').first()
        if codigo is None:
            messages.error(request, 'Código inválido o ya usado.')
            return redirect(destino)
        if codigo.expires_at < timezone.now():
            messages.error(request, 'El código expiró. Solicita uno nuevo.')
            return redirect(destino)
        usuario = Usuario.objects.filter(email=email).first()
        if usuario is None:
            messages.error(request, 'Usuario no encontrado.')
            return redirect(destino)

        usuario.set_password(password)
        usuario.save()
        codigo.used = True
        codigo.save()
        messages.success(request, 'Contraseña actualizada. Ya puedes iniciar sesión.')
        return redirect('login')

    return render(request, 'auth/recover.html', {'paso': paso, 'email': email})


# ================= mi perfil (cualquier usuario con sesión) =================
def _layout_para(usuario):
    return 'layouts/admin.html' if usuario.rol.name in ('admin', 'employee') else 'layouts/public.html'


def _valores_de(usuario):
    return {'name': usuario.name, 'email': usuario.email, 'document': usuario.document or '',
            'phone': usuario.phone or '', 'birth_date': usuario.birth_date.isoformat() if usuario.birth_date else '',
            'address': usuario.address or ''}


@rol_requerido('admin', 'employee', 'client')
def perfil(request):
    usuario = request.user
    valores = _valores_de(usuario)
    if request.method == 'POST':
        datos, error = validar_datos_personales(request.POST, usuario)
        if error:
            messages.error(request, error)
            valores = {k: request.POST.get(k, '') for k in valores}
        else:
            for campo, valor in datos.items():          # el rol y el estado nunca se cambian desde aquí
                setattr(usuario, campo, valor)
            usuario.save()
            messages.success(request, 'Tus datos se actualizaron correctamente.')
            return redirect('perfil')
    return render(request, 'usuarios/perfil.html', {'layout': _layout_para(usuario), 'v': valores})


@rol_requerido('admin', 'employee', 'client')
@require_POST
def perfil_contrasena(request):
    p = request.POST
    actual, nueva, confirmar = p.get('actual', ''), p.get('nueva', '').strip(), p.get('confirmar', '').strip()
    if not request.user.check_password(actual):
        messages.error(request, 'La contraseña actual no es correcta.')
    elif len(nueva) < 8:
        messages.error(request, 'La nueva contraseña debe tener mínimo 8 caracteres.')
    elif nueva != confirmar:
        messages.error(request, 'Las contraseñas nuevas no coinciden.')
    else:
        request.user.set_password(nueva)
        request.user.save()
        update_session_auth_hash(request, request.user)     # no te cierra la sesión
        messages.success(request, 'Tu contraseña se cambió correctamente.')
    return redirect('perfil')


# ================= gestión de usuarios (solo administrador) =================
def _es_ultimo_admin_activo(usuario):
    return (usuario.rol.name == 'admin' and usuario.is_active
            and not Usuario.objects.filter(rol__name='admin', is_active=True).exclude(pk=usuario.pk).exists())


@rol_requerido('admin')
def usuarios_lista(request):
    g = request.GET
    usuarios = Usuario.objects.select_related('rol').order_by('name')
    q = g.get('q', '').strip()
    if q:
        usuarios = usuarios.filter(Q(name__icontains=q) | Q(email__icontains=q) | Q(document__icontains=q))
    if g.get('rol') in ROLES:
        usuarios = usuarios.filter(rol__name=g['rol'])
    if g.get('estado') == 'activo':
        usuarios = usuarios.filter(is_active=True)
    elif g.get('estado') == 'inactivo':
        usuarios = usuarios.filter(is_active=False)
    return render(request, 'usuarios/lista.html', {'usuarios': usuarios, 'f': g, 'roles': ROLES})


@rol_requerido('admin')
@require_POST
def usuario_estado(request, pk):
    usuario = get_object_or_404(Usuario.objects.select_related('rol'), pk=pk)
    if usuario.pk == request.user.pk:
        messages.error(request, 'No puedes deshabilitar tu propia cuenta.')
    elif usuario.is_active and _es_ultimo_admin_activo(usuario):
        messages.error(request, 'No se puede deshabilitar al único administrador activo.')
    else:
        usuario.is_active = not usuario.is_active
        usuario.save(update_fields=['is_active', 'updated_at'])
        messages.success(request, f'{usuario.name} fue {"habilitado" if usuario.is_active else "deshabilitado"}.')
    return redirect(request.POST.get('volver') or 'usuarios_lista')


@rol_requerido('admin')
def usuario_editar(request, pk):
    usuario = get_object_or_404(Usuario.objects.select_related('rol'), pk=pk)
    valores = _valores_de(usuario)
    valores.update({'role': usuario.rol.name, 'is_active': usuario.is_active})
    if request.method == 'POST':
        p = request.POST
        role = p.get('role', '')
        activo = p.get('is_active') == 'on'
        nueva = p.get('password', '').strip()
        datos, error = validar_datos_personales(p, usuario)
        if role not in ROLES:
            error = 'Seleccione un rol válido.'
        elif error:
            pass
        elif nueva and len(nueva) < 8:
            error = 'La nueva contraseña debe tener mínimo 8 caracteres.'
        elif usuario.pk == request.user.pk and (role != 'admin' or not activo):
            error = 'No puedes quitarte el rol de administrador ni deshabilitar tu propia cuenta.'
        elif _es_ultimo_admin_activo(usuario) and (role != 'admin' or not activo):
            error = 'No se puede cambiar el rol ni deshabilitar al único administrador activo.'
        if error:
            messages.error(request, error)
            valores = {**{k: p.get(k, '') for k in valores}, 'role': role, 'is_active': activo}
        else:
            for campo, valor in datos.items():
                setattr(usuario, campo, valor)
            usuario.rol, _ = Rol.objects.get_or_create(name=role, defaults={'display_name': ROLES[role]})
            usuario.is_active = activo
            if nueva:
                usuario.set_password(nueva)
            usuario.save()
            if nueva and usuario.pk == request.user.pk:
                update_session_auth_hash(request, usuario)
            messages.success(request, f'Los datos de {usuario.name} se actualizaron correctamente.')
            return redirect('usuarios_lista')
    return render(request, 'usuarios/editar.html', {'objeto': usuario, 'v': valores, 'roles': ROLES})
