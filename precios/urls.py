from django.urls import path
from . import views

app_name = "precios"
urlpatterns = [
    path("", views.precios, name="precios"),
    path("campanias/nueva/", views.crear_campania, name="crear_campania"),
    path("campanias/<int:pk>/vigente/", views.marcar_vigente, name="vigente"),
]
