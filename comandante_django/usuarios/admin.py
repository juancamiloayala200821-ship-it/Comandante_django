from django.contrib import admin

from .models import Rol, Usuario, CodigoRecuperacion

admin.site.register(Rol)
admin.site.register(Usuario)
admin.site.register(CodigoRecuperacion)
