from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("cuentas/", include("cuentas.urls")),
    path("productores/", include("productores.urls")),
    path("precios/", include("precios.urls")),
    path("acopio/", include("acopio.urls")),
    path("", include("inicio.urls")),
]
admin.site.site_header = "Administración · Sabor Andino"
admin.site.site_title = "Administración"
