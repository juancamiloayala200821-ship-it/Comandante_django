from django.conf import settings
from django.db import models


class Categoria(models.Model):
    name = models.CharField(max_length=255, unique=True, db_column='nombre')
    description = models.TextField(blank=True, null=True, db_column='descripcion')
    is_active = models.BooleanField(default=True, db_column='activo')
    created_at = models.DateTimeField(auto_now_add=True, db_column='creado_en')
    updated_at = models.DateTimeField(auto_now=True, db_column='actualizado_en')

    class Meta:
        db_table = 'categorias'

    def __str__(self):
        return self.name


class Proveedor(models.Model):
    nit = models.CharField(max_length=255, unique=True, db_column='nit')
    name = models.CharField(max_length=255, db_column='nombre')
    contact_name = models.CharField(max_length=255, blank=True, null=True, db_column='nombre_contacto')
    phone = models.CharField(max_length=255, blank=True, null=True, db_column='telefono')
    email = models.CharField(max_length=255, blank=True, null=True, db_column='correo')
    address = models.CharField(max_length=255, blank=True, null=True, db_column='direccion')
    is_active = models.BooleanField(default=True, db_column='activo')
    created_at = models.DateTimeField(auto_now_add=True, db_column='creado_en')
    updated_at = models.DateTimeField(auto_now=True, db_column='actualizado_en')

    class Meta:
        db_table = 'proveedores'

    def __str__(self):
        return self.name


class Producto(models.Model):
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, db_column='categoria_id')
    proveedor = models.ForeignKey(Proveedor, on_delete=models.PROTECT, db_column='proveedor_id')
    code = models.CharField(max_length=255, unique=True, db_column='codigo')
    name = models.CharField(max_length=255, db_column='nombre')
    short_description = models.TextField(blank=True, null=True, db_column='descripcion_corta')
    description = models.TextField(blank=True, null=True, db_column='descripcion')
    usage_description = models.TextField(blank=True, null=True, db_column='descripcion_uso')
    colors_available = models.TextField(blank=True, null=True, db_column='colores_disponibles')
    materials = models.TextField(blank=True, null=True, db_column='materiales')
    purchase_price = models.DecimalField(max_digits=12, decimal_places=2, db_column='precio_compra')
    sale_price = models.DecimalField(max_digits=12, decimal_places=2, db_column='precio_venta')
    stock = models.PositiveIntegerField(default=0, db_column='existencias')
    min_stock = models.PositiveIntegerField(default=0, db_column='existencias_minimas')
    photo = models.CharField(max_length=255, blank=True, null=True, db_column='foto')
    is_active = models.BooleanField(default=True, db_column='activo')
    created_at = models.DateTimeField(auto_now_add=True, db_column='creado_en')
    updated_at = models.DateTimeField(auto_now=True, db_column='actualizado_en')

    class Meta:
        db_table = 'productos'

    @property
    def photo_url(self):
        return settings.MEDIA_URL + self.photo if self.photo else ''

    @property
    def stock_bajo(self):
        return self.stock <= self.min_stock

    def __str__(self):
        return f'{self.code} - {self.name}'


class HistorialProducto(models.Model):
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE, related_name='historial', db_column='producto_id')
    empleado = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, db_column='empleado_id')
    event_type = models.CharField(max_length=255, db_column='tipo_evento')
    title = models.CharField(max_length=255, db_column='titulo')
    description = models.TextField(blank=True, null=True, db_column='descripcion')
    quantity = models.IntegerField(blank=True, null=True, db_column='cantidad')
    stock_before = models.IntegerField(blank=True, null=True, db_column='existencias_antes')
    stock_after = models.IntegerField(blank=True, null=True, db_column='existencias_despues')
    event_date = models.DateField(db_column='fecha_evento')
    event_time = models.TimeField(db_column='hora_evento')
    created_at = models.DateTimeField(auto_now_add=True, db_column='creado_en')
    updated_at = models.DateTimeField(auto_now=True, db_column='actualizado_en')

    class Meta:
        db_table = 'historial_productos'
