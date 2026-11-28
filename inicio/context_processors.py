from django.conf import settings
from cuentas.permisos import permisos


def organizacion(request):
    return {"organizacion_nombre": settings.SITE_NAME}


def permisos_usuario(request):
    """Banderas de permisos para mostrar u ocultar menús según el rol."""
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return {"puede": {}}
    return {"puede": permisos(user)}
