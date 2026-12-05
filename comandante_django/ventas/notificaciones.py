from django.db import transaction
from django.utils.html import escape

from usuarios.correo_util import configurado, en_segundo_plano, enviar_correo


def _pesos(valor):
    return '$' + f'{int(round(valor)):,}'.replace(',', '.')


def enviar_factura(venta_id):
    """Envía al cliente el resumen de su factura. Si no tiene correo, no hace nada."""
    from .models import Venta
    venta = Venta.objects.select_related('cliente', 'empleado').get(pk=venta_id)
    cliente = venta.cliente
    if not cliente or not cliente.email:
        return
    detalles = list(venta.detalles.select_related('producto'))
    fecha = f'{venta.sale_date:%Y-%m-%d} {venta.sale_time:%H:%M}'

    lineas = '\n'.join(f'  - {d.producto.name}  x{d.quantity}  {_pesos(d.unit_price)}  =  {_pesos(d.total)}'
                       for d in detalles)
    texto = (f'Hola {cliente.name},\n\nGracias por tu compra en Ferretería El Comandante.\n\n'
             f'Factura: {venta.invoice_number}\nFecha: {fecha}\nPago: {venta.payment_method}\n\n'
             f'{lineas}\n\nTOTAL: {_pesos(venta.total)}\n\nFerretería El Comandante · Chapinero, Bogotá')

    filas = ''.join(
        f'<tr><td style="padding:8px;border-bottom:1px solid #e3f1fa">{escape(d.producto.name)}</td>'
        f'<td style="padding:8px;border-bottom:1px solid #e3f1fa;text-align:center">{d.quantity}</td>'
        f'<td style="padding:8px;border-bottom:1px solid #e3f1fa;text-align:right">{_pesos(d.unit_price)}</td>'
        f'<td style="padding:8px;border-bottom:1px solid #e3f1fa;text-align:right">{_pesos(d.total)}</td></tr>'
        for d in detalles)
    html = (f'<div style="font-family:Arial,sans-serif;max-width:560px;margin:auto;color:#1d3b4f">'
            f'<div style="background:#8fd0f2;color:#0f3e5c;padding:18px 22px;border-radius:8px 8px 0 0">'
            f'<h2 style="margin:0">⚔ Ferretería El Comandante</h2>'
            f'<p style="margin:4px 0 0">Factura {escape(venta.invoice_number)}</p></div>'
            f'<div style="border:1px solid #d3e6f3;border-top:0;padding:18px 22px;border-radius:0 0 8px 8px">'
            f'<p>Hola <b>{escape(cliente.name)}</b>, gracias por tu compra.</p>'
            f'<p style="font-size:13px;color:#6b8799">{fecha} · Pago: {escape(venta.payment_method or "")}</p>'
            f'<table style="width:100%;border-collapse:collapse;font-size:14px">'
            f'<tr style="background:#e3f1fa"><th style="padding:8px;text-align:left">Producto</th>'
            f'<th style="padding:8px">Cant.</th><th style="padding:8px;text-align:right">Precio</th>'
            f'<th style="padding:8px;text-align:right">Total</th></tr>{filas}</table>'
            f'<p style="text-align:right;font-size:20px;margin:16px 0 0"><b>Total: {_pesos(venta.total)}</b></p>'
            f'</div></div>')
    enviar_correo(cliente.email, f'Factura {venta.invoice_number} - Ferretería El Comandante',
                  texto, html, solo_si_configurado=True)


def avisar_factura(venta):
    """Envía la factura por correo en segundo plano (solo si hay cuenta de correo configurada y el cliente tiene correo)."""
    if venta.cliente_id and configurado():
        venta_id = venta.id

        def lanzar():
            try:
                en_segundo_plano(enviar_factura, venta_id)
            except Exception as e:           # nunca debe afectar la venta ya guardada
                print(f'[CORREO] No se pudo enviar la factura: {e}')

        transaction.on_commit(lanzar)
