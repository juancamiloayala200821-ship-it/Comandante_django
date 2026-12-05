import re


def qr_svg(texto):
    """Devuelve un código QR como SVG (texto). Si falta la librería qrcode, devuelve '' y no pasa nada."""
    try:
        import qrcode
        import qrcode.image.svg
    except ImportError:
        return ''
    imagen = qrcode.make(texto, image_factory=qrcode.image.svg.SvgPathImage, box_size=10, border=2)
    svg = imagen.to_string().decode('utf-8')
    svg = svg[svg.index('<svg'):]
    svg = re.sub(r'(<svg[^>]*?) width="[^"]*"', r'\1', svg, count=1)
    svg = re.sub(r'(<svg[^>]*?) height="[^"]*"', r'\1', svg, count=1)
    return svg.replace('<svg ', '<svg style="width:100%;height:100%" ', 1)
