"""Validación de los datos personales (se usa en el registro, el perfil y la gestión de usuarios)."""
import re
from datetime import date, timedelta

from django.core.exceptions import ValidationError
from django.core.validators import validate_email

from .models import Usuario

NOMBRE_RE = re.compile(r'[A-Za-zÁÉÍÓÚáéíóúÜüÑñ ]+')


def validar_datos_personales(p, usuario=None):
    """Devuelve (datos, None) si todo está bien, o (None, 'mensaje de error').

    `usuario` es la persona que se está editando: así su propio correo/documento no cuenta como repetido.
    """
    nombre = p.get('name', '').strip()
    correo = p.get('email', '').strip().lower()
    documento = p.get('document', '').strip()
    telefono = p.get('phone', '').strip()
    nacimiento = p.get('birth_date', '').strip()
    direccion = p.get('address', '').strip()

    otros = Usuario.objects.exclude(pk=usuario.pk) if usuario else Usuario.objects.all()

    if not NOMBRE_RE.fullmatch(nombre):
        return None, 'El nombre solo puede tener letras y espacios.'
    if not correo:
        return None, 'El correo es obligatorio.'
    try:
        validate_email(correo)
    except ValidationError:
        return None, 'Escribe un correo válido.'
    if otros.filter(email=correo).exists():
        return None, 'Ese correo ya está registrado.'
    if not re.fullmatch(r'\d{6,10}', documento):
        return None, 'El documento debe tener entre 6 y 10 dígitos.'
    if otros.filter(document=documento).exists():
        return None, 'Ese documento ya está registrado.'
    if not re.fullmatch(r'\d{10}', telefono):
        return None, 'El teléfono debe tener exactamente 10 dígitos.'
    try:
        fecha = date.fromisoformat(nacimiento)
    except ValueError:
        return None, 'Fecha de nacimiento inválida.'
    if fecha > date.today() - timedelta(days=18 * 365 + 5):
        return None, 'Debes ser mayor de 18 años.'

    return {'name': nombre, 'email': correo, 'document': documento, 'phone': telefono,
            'birth_date': fecha, 'address': direccion or None}, None
