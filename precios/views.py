from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from cuentas.permisos import FIJAR_PRECIOS, exigir_rol
from .forms import CampaniaForm, PrecioForm
from .models import Campania, PrecioReferencia


@login_required
def precios(request):
    """Precios de la campaña vigente. Todos consultan; solo Gerencia fija (HU09)."""
    campania = Campania.actual()
    form = None
    if campania:
        form = PrecioForm(request.POST or None, campania=campania)
        if request.method == "POST":
            exigir_rol(request.user, FIJAR_PRECIOS)
            if form.is_valid():
                PrecioReferencia.objects.update_or_create(
                    campania=campania,
                    producto=form.cleaned_data["producto"],
                    defaults={"precio_kg": form.cleaned_data["precio_kg"], "fijado_por": request.user},
                )
                messages.success(request, f"Precio de {form.cleaned_data['producto'].nombre} guardado.")
                return redirect("precios:precios")
    return render(request, "precios/precios.html", {
        "campania": campania,
        "precios": PrecioReferencia.objects.filter(campania=campania).select_related("producto", "fijado_por") if campania else [],
        "form": form,
        "campanias": Campania.objects.all(),
        "form_campania": CampaniaForm(),
    })


@login_required
@require_POST
def crear_campania(request):
    exigir_rol(request.user, FIJAR_PRECIOS)
    form = CampaniaForm(request.POST)
    if form.is_valid():
        form.save()
        messages.success(request, "Campaña creada. Marcala como vigente para usarla.")
    else:
        messages.error(request, "Revisá el año: ya existe o no es válido.")
    return redirect("precios:precios")


@login_required
@require_POST
def marcar_vigente(request, pk):
    exigir_rol(request.user, FIJAR_PRECIOS)
    campania = get_object_or_404(Campania, pk=pk)
    with transaction.atomic():
        Campania.objects.filter(vigente=True).update(vigente=False)
        campania.vigente = True
        campania.save(update_fields=["vigente"])
    messages.success(request, f"{campania} es la campaña vigente.")
    return redirect("precios:precios")
