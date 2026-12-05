from rest_framework.permissions import SAFE_METHODS, BasePermission


def rol_de(usuario):
    return usuario.rol.name if usuario.is_authenticated else None


def es_staff(usuario):
    return rol_de(usuario) in ('admin', 'employee')


class LecturaPublicaEscrituraStaff(BasePermission):
    """Cualquiera puede consultar; solo admin y empleado pueden crear, editar o borrar."""
    message = 'Solo el administrador o un empleado pueden modificar productos.'

    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or es_staff(request.user)


class LecturaPublicaEscrituraAdmin(BasePermission):
    """Cualquiera puede consultar; solo el administrador puede crear, editar o borrar."""
    message = 'Solo el administrador puede modificar esto.'

    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or rol_de(request.user) == 'admin'


class SoloAdmin(BasePermission):
    message = 'Solo el administrador puede acceder a este recurso.'

    def has_permission(self, request, view):
        return rol_de(request.user) == 'admin'


class SoloStaff(BasePermission):
    message = 'Solo el personal (administrador o empleado) puede acceder a este recurso.'

    def has_permission(self, request, view):
        return es_staff(request.user)
