from django.urls import path
from . import views

app_name = "acopio"
urlpatterns = [
    path("", views.comprobantes, name="comprobantes"),
    path("nuevo/", views.nuevo_comprobante, name="nuevo"),
    path("<int:pk>/", views.detalle_comprobante, name="detalle"),
    path("<int:pk>/anular/", views.anular, name="anular"),
    path("anticipos/", views.anticipos, name="anticipos"),
    path("anticipos/<int:pk>/anular/", views.anular_anticipo_vista, name="anular_anticipo"),
    path("anticipos/nuevo/", views.nuevo_anticipo, name="nuevo_anticipo"),
    path("cuentas/saldos/", views.saldos, name="saldos"),
    path("cuentas/listado/", views.listado_periodo, name="listado"),
    path("cuentas/<int:pk>/", views.cuenta, name="cuenta"),
]
