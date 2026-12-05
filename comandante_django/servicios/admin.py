from django.contrib import admin

from .models import PerfilEmpleado, SolicitudServicio, Queja, Reembolso

admin.site.register(PerfilEmpleado)
admin.site.register(SolicitudServicio)
admin.site.register(Queja)
admin.site.register(Reembolso)
