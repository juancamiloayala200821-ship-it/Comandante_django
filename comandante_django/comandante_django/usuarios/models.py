from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone


class Rol(models.Model):
    """roles: admin, employee, client"""
    name = models.CharField(max_length=255, unique=True, db_column='nombre')
    display_name = models.CharField(max_length=255, db_column='nombre_visible')
    created_at = models.DateTimeField(auto_now_add=True, db_column='creado_en')
    updated_at = models.DateTimeField(auto_now=True, db_column='actualizado_en')

    class Meta:
        db_table = 'roles'

    def __str__(self):
        return self.display_name


class UsuarioManager(BaseUserManager):
    def create_user(self, email, password=None, **extra):
        if not email:
            raise ValueError('El email es obligatorio')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra):
        rol, _ = Rol.objects.get_or_create(name='admin', defaults={'display_name': 'Administrador'})
        extra.setdefault('rol', rol)
        extra.setdefault('is_superuser', True)
        return self.create_user(email, password, **extra)


class Usuario(AbstractBaseUser, PermissionsMixin):
    rol = models.ForeignKey(Rol, on_delete=models.PROTECT, related_name='usuarios', db_column='rol_id')
    name = models.CharField(max_length=255, db_column='nombre')
    email = models.EmailField(unique=True, db_column='correo')
    document = models.CharField(max_length=255, unique=True, null=True, blank=True, db_column='documento')
    phone = models.CharField(max_length=255, null=True, blank=True, db_column='telefono')
    birth_date = models.DateField(null=True, blank=True, db_column='fecha_nacimiento')
    address = models.CharField(max_length=255, null=True, blank=True, db_column='direccion')
    photo = models.CharField(max_length=255, null=True, blank=True, db_column='foto')
    is_active = models.BooleanField(default=True, db_column='activo')
    last_login_ip = models.CharField(max_length=255, null=True, blank=True, db_column='ultima_ip')
    created_at = models.DateTimeField(default=timezone.now, db_column='creado_en')
    updated_at = models.DateTimeField(auto_now=True, db_column='actualizado_en')

    # AbstractBaseUser ya trae last_login (equivale a last_login_at)
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['name']
    objects = UsuarioManager()

    class Meta:
        db_table = 'usuarios'

    @property
    def is_staff(self):
        return self.rol.name == 'admin'

    @property
    def es_admin(self):
        return self.rol.name == 'admin'

    @property
    def es_empleado(self):
        return self.rol.name == 'employee'

    @property
    def es_cliente(self):
        return self.rol.name == 'client'

    def __str__(self):
        return self.name


class CodigoRecuperacion(models.Model):
    email = models.EmailField(db_column='correo')
    code = models.CharField(max_length=10, db_column='codigo')
    expires_at = models.DateTimeField(db_column='expira_en')
    used = models.BooleanField(default=False, db_column='usado')
    created_at = models.DateTimeField(auto_now_add=True, db_column='creado_en')
    updated_at = models.DateTimeField(auto_now=True, db_column='actualizado_en')

    class Meta:
        db_table = 'codigos_recuperacion'
