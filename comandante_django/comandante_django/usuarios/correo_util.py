"""Envío de correos. Usa los datos de config/correo.py. Hay 3 formas, en este orden:

1. Google Apps Script (APPS_SCRIPT_URL): sale por HTTPS (puerto 443). Funciona aunque la red
   (colegio, SENA, empresa) bloquee el correo normal. Usa tu cuenta de Gmail.
2. Gmail SMTP (EMAIL_USER + EMAIL_PASSWORD): el método clásico; prueba el puerto 587 y luego el 465.
3. Sin nada configurado: el mensaje se imprime en la consola del servidor.
"""
import json
import smtplib
import threading
import urllib.error
import urllib.request

from django.core.mail import EmailMultiAlternatives, get_connection

from config import correo

AYUDA_RED = ('Si dice "Connection unexpectedly closed" o "timed out", tu red bloquea el correo normal: '
             'usa APPS_SCRIPT_URL (ver google_apps_script.gs) o conecta el computador a los datos del celular.')


def _config(nombre, defecto=''):
    return getattr(correo, nombre, defecto) or defecto


def usa_apps_script():
    return bool(_config('APPS_SCRIPT_URL'))


def usa_smtp():
    return bool(_config('EMAIL_USER') and _config('EMAIL_PASSWORD'))


def configurado():
    return usa_apps_script() or usa_smtp()


def _enviar_apps_script(destino, asunto, texto, html):
    datos = json.dumps({'token': _config('APPS_SCRIPT_TOKEN'), 'to': destino, 'subject': asunto,
                        'body': texto, 'html': html or ''}).encode('utf-8')
    peticion = urllib.request.Request(_config('APPS_SCRIPT_URL'), data=datos, method='POST',
                                      headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(peticion, timeout=25) as respuesta:
        contenido = respuesta.read().decode('utf-8', errors='replace')
    try:
        resultado = json.loads(contenido)
    except ValueError:
        raise RuntimeError('Google no devolvió la respuesta esperada. En "Implementar" el acceso debe ser '
                           '"Cualquier persona" y la URL debe terminar en /exec.')
    if not resultado.get('ok'):
        raise RuntimeError(f'El script respondió: {resultado.get("error")}')


def _enviar_smtp(destino, asunto, texto, html):
    usuario = _config('EMAIL_USER')
    clave = _config('EMAIL_PASSWORD').replace(' ', '')
    puerto = int(_config('EMAIL_PORT', 587))
    ultimo_error = None
    for p in (puerto, 465 if puerto != 465 else 587):          # si falla uno, prueba el otro puerto
        try:
            conexion = get_connection(
                backend='django.core.mail.backends.smtp.EmailBackend',
                host=_config('EMAIL_HOST', 'smtp.gmail.com'), port=p, username=usuario, password=clave,
                use_ssl=(p == 465), use_tls=(p != 465), timeout=10,
            )
            mensaje = EmailMultiAlternatives(asunto, texto, f'Ferretería El Comandante <{usuario}>',
                                             [destino], connection=conexion)
            if html:
                mensaje.attach_alternative(html, 'text/html')
            mensaje.send()
            return
        except smtplib.SMTPAuthenticationError:
            raise                                               # contraseña mala: el otro puerto no ayuda
        except Exception as e:
            ultimo_error = e
    raise ultimo_error


def _enviar_consola(destino, asunto, texto, html):
    conexion = get_connection(backend='django.core.mail.backends.console.EmailBackend')
    EmailMultiAlternatives(asunto, texto, 'Ferretería El Comandante <no-reply@elcomandante.local>',
                           [destino], connection=conexion).send()


def enviar_correo(destino, asunto, texto, html=None, solo_si_configurado=False):
    """Envía un correo. Con solo_si_configurado=True no hace nada si no hay ningún método configurado."""
    if usa_apps_script():
        _enviar_apps_script(destino, asunto, texto, html)
    elif usa_smtp():
        _enviar_smtp(destino, asunto, texto, html)
    elif solo_si_configurado:
        return False
    else:
        _enviar_consola(destino, asunto, texto, html)
    return True


def en_segundo_plano(funcion, *args):
    """Ejecuta funcion(*args) en otro hilo para no hacer esperar al usuario. Los errores solo se imprimen."""
    def tarea():
        from django.db import connection
        try:
            funcion(*args)
        except Exception as e:
            print(f'[CORREO] No se pudo enviar: {e}')
            print(f'[CORREO] {AYUDA_RED}')
        finally:
            connection.close()
    threading.Thread(target=tarea, daemon=True).start()
