"""Consulta de APIs REST públicas (sin clave): clima de Bogotá y precio del dólar.

- Clima:  Open-Meteo        https://open-meteo.com
- Dólar:  ExchangeRate-API  https://www.exchangerate-api.com  (endpoint abierto)

Las respuestas se guardan en caché para no llamar a la API en cada visita.
Si la API no responde, las funciones devuelven None y la página sigue funcionando.
"""
import json
import urllib.request

from django.core.cache import cache

URL_CLIMA = ('https://api.open-meteo.com/v1/forecast?latitude=4.6486&longitude=-74.0615'
             '&current=temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code'
             '&timezone=America%2FBogota')
URL_DOLAR = 'https://open.er-api.com/v6/latest/USD'

TIEMPO_CLIMA = 10 * 60      # el clima se refresca cada 10 minutos
TIEMPO_DOLAR = 60 * 60      # el dólar cada hora
TIEMPO_ERROR = 60           # si falla, reintenta en 1 minuto

# código del clima (WMO) -> (descripción, emoji)
CLIMA = {
    0: ('Despejado', '☀️'), 1: ('Mayormente despejado', '🌤️'), 2: ('Parcialmente nublado', '⛅'),
    3: ('Nublado', '☁️'), 45: ('Niebla', '🌫️'), 48: ('Niebla', '🌫️'),
    51: ('Llovizna ligera', '🌦️'), 53: ('Llovizna', '🌦️'), 55: ('Llovizna fuerte', '🌦️'),
    56: ('Llovizna helada', '🌧️'), 57: ('Llovizna helada', '🌧️'),
    61: ('Lluvia ligera', '🌧️'), 63: ('Lluvia', '🌧️'), 65: ('Lluvia fuerte', '🌧️'),
    66: ('Lluvia helada', '🌧️'), 67: ('Lluvia helada', '🌧️'),
    71: ('Nieve ligera', '🌨️'), 73: ('Nieve', '🌨️'), 75: ('Nieve fuerte', '🌨️'), 77: ('Granizo fino', '🌨️'),
    80: ('Chubascos ligeros', '🌦️'), 81: ('Chubascos', '🌧️'), 82: ('Chubascos fuertes', '⛈️'),
    85: ('Chubascos de nieve', '🌨️'), 86: ('Chubascos de nieve', '🌨️'),
    95: ('Tormenta', '⛈️'), 96: ('Tormenta con granizo', '⛈️'), 99: ('Tormenta con granizo', '⛈️'),
}


def _pedir(url):
    """Hace la petición GET y devuelve el JSON."""
    peticion = urllib.request.Request(url, headers={'User-Agent': 'FerreteriaElComandante/1.0'})
    with urllib.request.urlopen(peticion, timeout=4) as respuesta:
        return json.loads(respuesta.read().decode('utf-8'))


def _con_cache(clave, tiempo, obtener):
    guardado = cache.get(clave)
    if guardado is not None:
        return guardado or None          # False = falló hace poco
    try:
        datos = obtener()
    except Exception:
        cache.set(clave, False, TIEMPO_ERROR)
        return None
    cache.set(clave, datos, tiempo)
    return datos


def obtener_clima():
    def consultar():
        actual = _pedir(URL_CLIMA)['current']
        descripcion, icono = CLIMA.get(actual['weather_code'], ('Sin datos', '🌡️'))
        return {
            'ciudad': 'Bogotá',
            'temperatura': round(actual['temperature_2m']),
            'humedad': round(actual['relative_humidity_2m']),
            'viento_kmh': round(actual['wind_speed_10m']),
            'descripcion': descripcion,
            'icono': icono,
            'fuente': 'open-meteo.com',
        }
    return _con_cache('clima_bogota', TIEMPO_CLIMA, consultar)


def obtener_dolar():
    def consultar():
        datos = _pedir(URL_DOLAR)
        if datos.get('result') != 'success':
            raise ValueError('respuesta inválida')
        return {
            'moneda': 'COP',
            'pesos_por_dolar': round(float(datos['rates']['COP']), 2),
            'actualizado': datos.get('time_last_update_utc', ''),
            'fuente': 'open.er-api.com',
        }
    return _con_cache('dolar_cop', TIEMPO_DOLAR, consultar)
