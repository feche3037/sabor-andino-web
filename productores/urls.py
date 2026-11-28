from django.urls import path
from . import views

app_name = "productores"
urlpatterns = [
    path("", views.ProductorListView.as_view(), name="lista"),
    path("nuevo/", views.ProductorCreateView.as_view(), name="crear"),
    path("<int:pk>/", views.ProductorDetailView.as_view(), name="detalle"),
    path("<int:pk>/editar/", views.ProductorUpdateView.as_view(), name="editar"),
    path("<int:pk>/estado/", views.cambiar_estado, name="estado"),
    path("<int:pk>/productos/agregar/", views.vincular_producto, name="vincular"),
    path("<int:pk>/productos/<int:producto_pk>/quitar/", views.quitar_producto, name="quitar"),
    path("productos/", views.ProductoListView.as_view(), name="productos"),
    path("productos/nuevo/", views.ProductoCreateView.as_view(), name="producto_crear"),
    path("productos/<int:pk>/", views.ProductoDetailView.as_view(), name="producto_detalle"),
    path("productos/<int:pk>/editar/", views.ProductoUpdateView.as_view(), name="producto_editar"),
]
