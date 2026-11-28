from django.contrib.auth.views import LogoutView
from django.urls import path
from . import views

app_name = "cuentas"
urlpatterns = [
    path("ingresar/", views.AccesoView.as_view(), name="login"),
    path("salir/", LogoutView.as_view(), name="logout"),
    path("registrarse/", views.registro, name="registro"),
    path("pendiente/", views.pendiente, name="pendiente"),
    path("solicitudes/", views.solicitudes, name="solicitudes"),
    path("solicitudes/<int:pk>/resolver/", views.resolver, name="resolver"),
    path("usuarios/", views.usuarios, name="usuarios"),
    path("usuarios/<int:pk>/modificar/", views.modificar_usuario, name="modificar_usuario"),
    path("perfil/", views.perfil, name="perfil"),
    path("perfil/clave/", views.CambiarClaveView.as_view(), name="cambiar_clave"),
]
