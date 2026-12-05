"""Diagnóstico del correo. Uso (en la carpeta donde está manage.py, con el entorno activado):

    python probar_correo.py                  -> revisa qué método tienes y si tu red deja salir el correo
    python probar_correo.py alguien@gmail.com -> además envía un correo de prueba a esa dirección
"""
import os
import socket
import sys

import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from usuarios import correo_util  # noqa: E402


def puerto_abierto(host, puerto):
    try:
        with socket.create_connection((host, puerto), timeout=6):
            return True
    except OSError:
        return False


print('=== 1) ¿Qué método de envío tienes configurado? ===')
if correo_util.usa_apps_script():
    print('Google Apps Script (HTTPS)  <- el más seguro contra bloqueos de red')
elif correo_util.usa_smtp():
    print('Gmail SMTP (usuario + contraseña de aplicación)')
else:
    print('Ninguno: los correos solo se muestran en la consola. Llena config/correo.py')

print('\n=== 2) ¿Tu red deja salir el correo? ===')
smtp587 = puerto_abierto('smtp.gmail.com', 587)
smtp465 = puerto_abierto('smtp.gmail.com', 465)
https = puerto_abierto('script.google.com', 443)
print(f'Gmail SMTP puerto 587 : {"ABIERTO" if smtp587 else "BLOQUEADO"}')
print(f'Gmail SMTP puerto 465 : {"ABIERTO" if smtp465 else "BLOQUEADO"}')
print(f'Google por HTTPS (443): {"ABIERTO" if https else "BLOQUEADO (revisa tu internet)"}')
if not (smtp587 or smtp465) and https:
    print('\n-> Tu red bloquea el correo normal (SMTP), pero deja pasar HTTPS.')
    print('   Usa google_apps_script.gs (instrucciones dentro del archivo).')
elif not (smtp587 or smtp465 or https):
    print('\n-> No hay conexión a Google. Revisa que el computador tenga internet.')

destino = sys.argv[1] if len(sys.argv) > 1 else None
if destino:
    print(f'\n=== 3) Enviando correo de prueba a {destino} ===')
    try:
        correo_util.enviar_correo(destino, 'Prueba - Ferretería El Comandante',
                                  'Si lees esto, el correo del sistema funciona.')
        print('Enviado. Revisa la bandeja de entrada y la carpeta de spam.')
    except Exception as e:
        print(f'FALLÓ: {type(e).__name__}: {e}')
else:
    print('\nPara enviar una prueba real:  python probar_correo.py tucorreo@gmail.com')
