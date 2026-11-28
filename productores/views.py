from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView, UpdateView
from cuentas.permisos import EDITAR_PRODUCTORES, EDITAR_PRODUCTOS, RolRequeridoMixin, exigir_rol
from .forms import ProductoForm, ProductorForm, VincularProductoForm
from .models import Producto, Productor, ProductorProducto


class GuardadoSeguroMixin:
    def form_valid(self, form):
        try:
            with transaction.atomic():
                response = super().form_valid(form)
        except IntegrityError:
            form.add_error(None, "No se pudo guardar: otro registro usa esos datos. Revisá e intentá de nuevo.")
            return self.form_invalid(form)
        messages.success(self.request, "Cambios guardados.")
        return response


# ------------------------------------------------------------------ productores
class ProductorListView(LoginRequiredMixin, ListView):
    """Listado con buscador por nombre, apellido o localidad (HU06)."""

    model = Productor
    template_name = "productores/lista.html"
    paginate_by = 15

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.GET.get("q", "").strip()[:100]
        if q:
            qs = qs.filter(Q(nombre__icontains=q) | Q(apellido__icontains=q) | Q(localidad__icontains=q) | Q(dni_cuit__startswith=q))
        if self.request.GET.get("estado") == "inactivos":
            qs = qs.filter(activo=False)
        elif self.request.GET.get("estado") != "todos":
            qs = qs.filter(activo=True)
        return qs


class ProductorDetailView(LoginRequiredMixin, DetailView):
    model = Productor
    template_name = "productores/detalle.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["vinculos"] = ProductorProducto.objects.filter(productor=self.object).select_related("producto")
        ctx["form_vincular"] = VincularProductoForm(productor=self.object)
        return ctx


class ProductorCreateView(RolRequeridoMixin, GuardadoSeguroMixin, CreateView):
    """Alta de productor (HU05)."""

    roles = EDITAR_PRODUCTORES
    model = Productor
    form_class = ProductorForm
    template_name = "productores/formulario.html"

    def form_valid(self, form):
        form.instance.creado_por = self.request.user
        form.instance.actualizado_por = self.request.user
        return super().form_valid(form)


class ProductorUpdateView(RolRequeridoMixin, GuardadoSeguroMixin, UpdateView):
    """Modificación de datos del productor (HU07)."""

    roles = EDITAR_PRODUCTORES
    model = Productor
    form_class = ProductorForm
    template_name = "productores/formulario.html"

    def form_valid(self, form):
        form.instance.actualizado_por = self.request.user
        return super().form_valid(form)


@login_required
@require_POST
def cambiar_estado(request, pk):
    """Activar o desactivar sin borrar (HU08)."""
    exigir_rol(request.user, EDITAR_PRODUCTORES)
    productor = get_object_or_404(Productor, pk=pk)
    productor.activo = not productor.activo
    productor.actualizado_por = request.user
    productor.save(update_fields=["activo", "actualizado_por", "actualizado"])
    messages.success(request, f"{productor.nombre_completo} quedó {'activo' if productor.activo else 'inactivo'}.")
    return redirect(productor)


@login_required
@require_POST
def vincular_producto(request, pk):
    """Agregar un producto a la ficha del productor (HU17)."""
    exigir_rol(request.user, EDITAR_PRODUCTORES)
    productor = get_object_or_404(Productor, pk=pk)
    form = VincularProductoForm(request.POST, productor=productor)
    if form.is_valid():
        ProductorProducto.objects.get_or_create(productor=productor, producto=form.cleaned_data["producto"])
        messages.success(request, "Producto agregado.")
    else:
        messages.error(request, "Elegí un producto válido.")
    return redirect(productor)


@login_required
@require_POST
def quitar_producto(request, pk, producto_pk):
    """Quitar un producto de la ficha, sin borrar el producto (HU17)."""
    exigir_rol(request.user, EDITAR_PRODUCTORES)
    productor = get_object_or_404(Productor, pk=pk)
    ProductorProducto.objects.filter(productor=productor, producto_id=producto_pk).delete()
    messages.success(request, "Producto quitado de la ficha.")
    return redirect(productor)


# ------------------------------------------------------------------ productos
class ProductoListView(LoginRequiredMixin, ListView):
    model = Producto
    template_name = "productores/productos.html"
    paginate_by = 20


class ProductoDetailView(LoginRequiredMixin, DetailView):
    model = Producto
    template_name = "productores/producto_detalle.html"


class ProductoCreateView(RolRequeridoMixin, GuardadoSeguroMixin, CreateView):
    roles = EDITAR_PRODUCTOS
    model = Producto
    form_class = ProductoForm
    template_name = "productores/producto_form.html"


class ProductoUpdateView(RolRequeridoMixin, GuardadoSeguroMixin, UpdateView):
    roles = EDITAR_PRODUCTOS
    model = Producto
    form_class = ProductoForm
    template_name = "productores/producto_form.html"
