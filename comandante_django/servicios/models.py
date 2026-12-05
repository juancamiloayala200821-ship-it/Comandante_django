from django.conf import settings
from django.db import models

from catalogo.models import Producto
from ventas.models import Venta

User = settings.AUTH_USER_MODEL


class PerfilEmpleado(models.Model):
    usuario = models.OneToOneField(User, on_delete=models.CASCADE, related_name='perfil', db_column='usuario_id')
    photo = models.CharField(max_length=255, blank=True, null=True, db_column='foto')
    personal_description = models.TextField(blank=True, null=True, db_column='descripcion_personal')
    specialty = models.CharField(max_length=255, blank=True, null=True, db_column='especialidad')
    experience_years = models.PositiveIntegerField(default=0, db_column='anios_experiencia')
    salary = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True, db_column='salario')
    stars = models.DecimalField(max_digits=3, decimal_places=2, default=0, db_column='estrellas')
    ratings_count = models.PositiveIntegerField(default=0, db_column='cantidad_calificaciones')
    is_available = models.BooleanField(default=True, db_column='disponible')
    created_at = models.DateTimeField(auto_now_add=True, db_column='creado_en')
    updated_at = models.DateTimeField(auto_now=True, db_column='actualizado_en')

    class Meta:
        db_table = 'perfiles_empleado'


class SolicitudServicio(models.Model):
    cliente = models.ForeignKey(User, on_delete=models.CASCADE, related_name='solicitudes', db_column='cliente_id')
    empleado = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name='servicios_asignados', db_column='empleado_id')
    description = models.TextField(db_column='descripcion')
    address = models.CharField(max_length=255, db_column='direccion')
    preferred_date = models.DateField(blank=True, null=True, db_column='fecha_preferida')
    preferred_time = models.TimeField(blank=True, null=True, db_column='hora_preferida')
    status = models.CharField(max_length=50, default='pendiente', db_column='estado')
    rating = models.PositiveSmallIntegerField(blank=True, null=True, db_column='calificacion')
    rating_comment = models.TextField(blank=True, null=True, db_column='comentario_calificacion')
    created_at = models.DateTimeField(auto_now_add=True, db_column='creado_en')
    updated_at = models.DateTimeField(auto_now=True, db_column='actualizado_en')

    class Meta:
        db_table = 'solicitudes_servicio'
        ordering = ['-id']


class Queja(models.Model):
    producto = models.ForeignKey(Producto, on_delete=models.SET_NULL, null=True, blank=True, db_column='producto_id')
    cliente = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                                related_name='quejas', db_column='cliente_id')
    empleado = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name='quejas_atendidas', db_column='empleado_id')
    complaint_type = models.CharField(max_length=255, blank=True, null=True, db_column='tipo_queja')
    subject = models.CharField(max_length=255, db_column='asunto')
    message = models.TextField(db_column='mensaje')
    status = models.CharField(max_length=50, default='pendiente', db_column='estado')
    answer = models.TextField(blank=True, null=True, db_column='respuesta')
    answered_at = models.DateTimeField(blank=True, null=True, db_column='respondida_en')
    created_at = models.DateTimeField(auto_now_add=True, db_column='creado_en')
    updated_at = models.DateTimeField(auto_now=True, db_column='actualizado_en')

    class Meta:
        db_table = 'quejas'
        ordering = ['-id']


class Reembolso(models.Model):
    venta = models.ForeignKey(Venta, on_delete=models.SET_NULL, null=True, blank=True, db_column='venta_id')
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT, db_column='producto_id')
    cliente = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                                related_name='reembolsos', db_column='cliente_id')
    empleado = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name='reembolsos_atendidos', db_column='empleado_id')
    quantity = models.PositiveIntegerField(default=1, db_column='cantidad')
    product_condition = models.CharField(max_length=255, blank=True, null=True, db_column='condicion_producto')
    reason = models.TextField(db_column='motivo')
    status = models.CharField(max_length=50, default='pendiente', db_column='estado')
    answer = models.TextField(blank=True, null=True, db_column='respuesta')
    resolved_at = models.DateTimeField(blank=True, null=True, db_column='resuelto_en')
    created_at = models.DateTimeField(auto_now_add=True, db_column='creado_en')
    updated_at = models.DateTimeField(auto_now=True, db_column='actualizado_en')

    class Meta:
        db_table = 'reembolsos'
        ordering = ['-id']
