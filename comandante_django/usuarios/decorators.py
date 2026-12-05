from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.views.decorators.cache import never_cache


def rol_requerido(*roles):
    """Permite el acceso solo a usuarios con alguno de los roles (admin, employee, client)."""
    def decorador(vista):
        @never_cache          # evita que el botón «atrás» muestre la página tras cerrar sesión
        @wraps(vista)
        def envoltura(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if request.user.rol.name not in roles:
                raise PermissionDenied
            return vista(request, *args, **kwargs)
        return envoltura
    return decorador
