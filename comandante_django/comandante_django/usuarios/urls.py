from django.urls import path

from . import views

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('registro/', views.registro, name='registro'),
    path('recuperar/', views.recuperar, name='recuperar'),

    path('perfil/', views.perfil, name='perfil'),
    path('perfil/contrasena/', views.perfil_contrasena, name='perfil_contrasena'),
    path('gestion/usuarios/', views.usuarios_lista, name='usuarios_lista'),
    path('gestion/usuarios/<int:pk>/editar/', views.usuario_editar, name='usuario_editar'),
    path('gestion/usuarios/<int:pk>/estado/', views.usuario_estado, name='usuario_estado'),
]
