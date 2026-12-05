# El Comandante — Django

## Arrancar
```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```
1. Crea la BD vacía en MySQL: `CREATE DATABASE comandante_django CHARACTER SET utf8mb4;`
2. `python manage.py migrate`
3. `python manage.py createsuperuser`
4. Crear roles `admin`, `employee`, `client` (desde /admin/ → Roles)
5. `python manage.py runserver`

## Orden de migración sugerido
1. usuarios: login, registro (código COMANDANTE-2026), recuperar contraseña
2. catalogo: CRUD Categorías, Proveedores, Productos + catálogo público
3. ventas: nueva venta (descuenta stock), lista, factura, reporte del día
4. ventas: carrito
5. servicios: solicitudes, quejas, reembolsos
6. dashboard admin + PDFs (xhtml2pdf)
