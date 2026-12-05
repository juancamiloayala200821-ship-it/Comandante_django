from django.urls import path

from . import views

urlpatterns = [
    path('solicitudes/', views.solicitudes, name='solicitudes'),
    path('solicitudes/crear/', views.crear, name='solicitud_crear'),
    path('solicitudes/calificar/', views.calificar, name='solicitud_calificar'),
    path('gestion/solicitudes/', views.gestion, name='solicitudes_gestion'),
    path('gestion/solicitudes/estado/', views.estado, name='solicitud_estado'),
    path('gestion/solicitudes/asignar/', views.asignar, name='solicitud_asignar'),

    path('gestion/tecnicos/', views.tecnicos_gestion, name='tecnicos_gestion'),
    path('gestion/tecnicos/crear/', views.tecnico_crear, name='tecnico_crear'),
    path('gestion/tecnicos/<int:pk>/editar/', views.tecnico_editar, name='tecnico_editar'),

    path('quejas/', views.quejas, name='quejas'),
    path('quejas/crear/', views.queja_crear, name='queja_crear'),
    path('gestion/quejas/', views.quejas_gestion, name='quejas_gestion'),
    path('gestion/quejas/responder/', views.queja_responder, name='queja_responder'),

    path('reembolsos/', views.reembolsos, name='reembolsos'),
    path('reembolsos/crear/', views.reembolso_crear, name='reembolso_crear'),
    path('gestion/reembolsos/', views.reembolsos_gestion, name='reembolsos_gestion'),
    path('gestion/reembolsos/resolver/', views.reembolso_resolver, name='reembolso_resolver'),
    path('gestion/quejas/reporte-pdf/', views.quejas_reporte, name='quejas_reporte_pdf'),
    path('gestion/reembolsos/reporte-pdf/', views.reembolsos_reporte, name='reembolsos_reporte_pdf'),
]
