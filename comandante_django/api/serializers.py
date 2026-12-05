from django.core.validators import RegexValidator
from rest_framework import serializers
from rest_framework.validators import UniqueValidator

from catalogo.models import Categoria, Producto, Proveedor
from ventas.models import DetalleVenta, Venta


class CategoriaSerializer(serializers.ModelSerializer):
    nombre = serializers.CharField(
        source='name', max_length=255,
        validators=[UniqueValidator(queryset=Categoria.objects.all(), message='Ya existe una categoría con ese nombre.')])
    descripcion = serializers.CharField(source='description', required=False, allow_blank=True, allow_null=True)
    activo = serializers.BooleanField(source='is_active', required=False, default=True)

    class Meta:
        model = Categoria
        fields = ['id', 'nombre', 'descripcion', 'activo']


class ProveedorSerializer(serializers.ModelSerializer):
    nit = serializers.CharField(
        max_length=255,
        validators=[UniqueValidator(queryset=Proveedor.objects.all(), message='Ya existe un proveedor con ese NIT.')])
    nombre = serializers.CharField(source='name', max_length=255)
    nombre_contacto = serializers.CharField(source='contact_name', required=False, allow_blank=True, allow_null=True)
    telefono = serializers.CharField(
        source='phone', required=False, allow_blank=True, allow_null=True,
        validators=[RegexValidator(r'^\d{7,15}$', 'El teléfono solo puede tener números (de 7 a 15 dígitos).')])
    correo = serializers.EmailField(source='email', required=False, allow_blank=True, allow_null=True)
    direccion = serializers.CharField(source='address', required=False, allow_blank=True, allow_null=True)
    activo = serializers.BooleanField(source='is_active', required=False, default=True)

    class Meta:
        model = Proveedor
        fields = ['id', 'nit', 'nombre', 'nombre_contacto', 'telefono', 'correo', 'direccion', 'activo']


class ProductoStaffSerializer(serializers.ModelSerializer):
    """Versión completa (admin y empleado): incluye precio de compra y stock mínimo."""
    codigo = serializers.CharField(
        source='code', max_length=255,
        validators=[UniqueValidator(queryset=Producto.objects.all(), message='Ya existe un producto con ese código.')])
    nombre = serializers.CharField(source='name', max_length=255)
    categoria = serializers.PrimaryKeyRelatedField(queryset=Categoria.objects.filter(is_active=True))
    proveedor = serializers.PrimaryKeyRelatedField(queryset=Proveedor.objects.filter(is_active=True))
    categoria_nombre = serializers.CharField(source='categoria.name', read_only=True)
    proveedor_nombre = serializers.CharField(source='proveedor.name', read_only=True)
    descripcion_corta = serializers.CharField(source='short_description', required=False, allow_blank=True, allow_null=True)
    descripcion = serializers.CharField(source='description', required=False, allow_blank=True, allow_null=True)
    descripcion_uso = serializers.CharField(source='usage_description', required=False, allow_blank=True, allow_null=True)
    colores_disponibles = serializers.CharField(source='colors_available', required=False, allow_blank=True, allow_null=True)
    materiales = serializers.CharField(source='materials', required=False, allow_blank=True, allow_null=True)
    precio_compra = serializers.DecimalField(source='purchase_price', max_digits=12, decimal_places=2, min_value=0)
    precio_venta = serializers.DecimalField(source='sale_price', max_digits=12, decimal_places=2, min_value=0.01)
    existencias = serializers.IntegerField(source='stock', min_value=0)
    existencias_minimas = serializers.IntegerField(source='min_stock', min_value=0, required=False, default=0)
    foto = serializers.SerializerMethodField()
    activo = serializers.BooleanField(source='is_active', required=False, default=True)

    class Meta:
        model = Producto
        fields = ['id', 'codigo', 'nombre', 'categoria', 'categoria_nombre', 'proveedor', 'proveedor_nombre',
                  'descripcion_corta', 'descripcion', 'descripcion_uso', 'colores_disponibles', 'materiales',
                  'precio_compra', 'precio_venta', 'existencias', 'existencias_minimas', 'foto', 'activo']

    def get_foto(self, obj):
        return obj.photo_url or None

    def validate(self, datos):
        compra = datos.get('purchase_price', getattr(self.instance, 'purchase_price', None))
        venta = datos.get('sale_price', getattr(self.instance, 'sale_price', None))
        if compra is not None and venta is not None and venta < compra:
            raise serializers.ValidationError({'precio_venta': 'El precio de venta no puede ser menor al precio de compra.'})
        return datos


class ProductoPublicoSerializer(ProductoStaffSerializer):
    """Versión pública: sin precio de compra ni stock mínimo."""
    class Meta(ProductoStaffSerializer.Meta):
        fields = ['id', 'codigo', 'nombre', 'categoria', 'categoria_nombre', 'proveedor_nombre',
                  'descripcion_corta', 'descripcion', 'descripcion_uso', 'colores_disponibles', 'materiales',
                  'precio_venta', 'existencias', 'foto']


class DetalleVentaSerializer(serializers.ModelSerializer):
    producto = serializers.CharField(source='producto.name')
    cantidad = serializers.IntegerField(source='quantity')
    precio_unitario = serializers.DecimalField(source='unit_price', max_digits=12, decimal_places=2)

    class Meta:
        model = DetalleVenta
        fields = ['producto', 'cantidad', 'precio_unitario', 'total']


class VentaSerializer(serializers.ModelSerializer):
    numero_factura = serializers.CharField(source='invoice_number')
    fecha = serializers.DateField(source='sale_date')
    hora = serializers.TimeField(source='sale_time')
    empleado = serializers.CharField(source='empleado.name', default=None)
    cliente = serializers.CharField(source='cliente.name', default=None)
    metodo_pago = serializers.CharField(source='payment_method')
    estado = serializers.CharField(source='status')
    detalles = DetalleVentaSerializer(many=True, read_only=True)

    class Meta:
        model = Venta
        fields = ['id', 'numero_factura', 'fecha', 'hora', 'empleado', 'cliente', 'metodo_pago', 'estado', 'total', 'detalles']
