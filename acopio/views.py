from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from cuentas.permisos import (ANULAR_COMPROBANTES, REGISTRAR_ACOPIO, REGISTRAR_ANTICIPOS, VER_CUENTAS,
                              exigir_rol, tiene_rol)
from precios.models import Campania
from productores.models import Productor
from .forms import AnticipoForm, AnulacionForm, ComprobanteForm, PeriodoForm
from .models import Anticipo, Comprobante
from .services import ReglaDeNegocio, anular_anticipo, anular_comprobante, cuenta_productor, registrar_comprobante, saldos_pendientes


@login_required
def comprobantes(request):
    campania = Campania.actual()
    qs = Comprobante.objects.select_related("productor", "producto").filter(campania=campania)
    q = request.GET.get("q", "").strip()[:60]
    if q:
        qs = qs.filter(Q(numero__icontains=q) | Q(numero_papel__icontains=q) | Q(productor__apellido__icontains=q) | Q(productor__nombre__icontains=q))
    return render(request, "acopio/comprobantes.html", {"campania": campania, "comprobantes": qs[:100]})


@login_required
def nuevo_comprobante(request):
    """Registrar un comprobante en el momento o en carga diferida (HU10, HU11)."""
    exigir_rol(request.user, REGISTRAR_ACOPIO)
    form = ComprobanteForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        try:
            comprobante = registrar_comprobante(
                usuario=request.user, productor=d["productor"], producto=d["producto"], procedencia=d["procedencia"],
                kilos_brutos=d["kilos_brutos"], tara=d["tara"], humedad=d["humedad"],
                fecha_entrega=d.get("fecha_entrega"), carga_diferida=d["carga_diferida"], numero_papel=d.get("numero_papel", ""),
            )
        except ReglaDeNegocio as error:
            form.add_error(None, str(error))
        else:
            messages.success(request, f"Comprobante {comprobante.numero} registrado.")
            return redirect(comprobante)
    return render(request, "acopio/comprobante_form.html", {"form": form, "campania": Campania.actual()})


@login_required
def detalle_comprobante(request, pk):
    comprobante = get_object_or_404(Comprobante.objects.select_related("productor", "producto", "registrado_por", "anulado_por", "autorizado_anulacion_por"), pk=pk)
    return render(request, "acopio/comprobante_detalle.html", {"c": comprobante, "form_anular": AnulacionForm()})


@login_required
@require_POST
def anular(request, pk):
    """Anular con motivo, solo Compras (HU12)."""
    exigir_rol(request.user, ANULAR_COMPROBANTES)
    comprobante = get_object_or_404(Comprobante, pk=pk)
    form = AnulacionForm(request.POST, request=request)
    if form.is_valid():
        try:
            anular_comprobante(comprobante_id=pk, motivo=form.cleaned_data["motivo"], usuario=request.user, autoriza=form.autoriza)
        except ReglaDeNegocio as error:
            form.add_error(None, str(error))
        else:
            messages.success(request, "Comprobante anulado con autorización de Gerencia.")
            return redirect("acopio:detalle", pk=pk)
    return render(request, "acopio/comprobante_detalle.html", {"c": comprobante, "form_anular": form})


@login_required
def anticipos(request):
    campania = Campania.actual()
    return render(request, "acopio/anticipos.html", {
        "campania": campania,
        "anticipos": Anticipo.objects.filter(campania=campania).select_related("productor", "registrado_por", "anulado_por")[:100],
    })


@login_required
def anular_anticipo_vista(request, pk):
    """Anular un anticipo con motivo y autorización de Gerencia: no se borra."""
    exigir_rol(request.user, ANULAR_COMPROBANTES)
    anticipo = get_object_or_404(Anticipo.objects.select_related("productor"), pk=pk)
    form = AnulacionForm(request.POST or None, request=request)
    if request.method == "POST" and form.is_valid():
        try:
            anular_anticipo(anticipo_id=pk, motivo=form.cleaned_data["motivo"], usuario=request.user, autoriza=form.autoriza)
        except ReglaDeNegocio as error:
            form.add_error(None, str(error))
        else:
            messages.success(request, "Anticipo anulado con autorización de Gerencia.")
            return redirect("acopio:anticipos")
    return render(request, "acopio/anticipo_anular.html", {"a": anticipo, "form": form})


@login_required
def nuevo_anticipo(request):
    """Registrar un anticipo, con aviso de posible duplicado (HU13)."""
    exigir_rol(request.user, REGISTRAR_ANTICIPOS)
    campania = Campania.actual()
    form = AnticipoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if campania is None:
            form.add_error(None, "No hay una campaña vigente. Gerencia tiene que fijarla.")
        else:
            anticipo = form.save(commit=False)
            anticipo.campania = campania
            anticipo.registrado_por = request.user
            anticipo.save()
            messages.success(request, "Anticipo registrado.")
            return redirect("acopio:anticipos")
    return render(request, "acopio/anticipo_form.html", {"form": form, "campania": campania})


@login_required
def cuenta(request, pk):
    """Cuenta del productor: kilos, importe, anticipos, saldo y fecha de pago (HU14)."""
    exigir_rol(request.user, VER_CUENTAS)
    productor = get_object_or_404(Productor, pk=pk)
    campania = Campania.actual()
    datos = cuenta_productor(productor, campania) if campania else None
    return render(request, "acopio/cuenta.html", {"productor": productor, "campania": campania, "c": datos})


@login_required
def listado_periodo(request):
    """Comprobantes por período y productor, con totales (HU15)."""
    exigir_rol(request.user, VER_CUENTAS)
    form = PeriodoForm(request.GET or None)
    qs = Comprobante.objects.filter(estado="registrado").select_related("productor", "producto")
    if form.is_valid():
        d = form.cleaned_data
        if d.get("desde"):
            qs = qs.filter(fecha_entrega__date__gte=d["desde"])
        if d.get("hasta"):
            qs = qs.filter(fecha_entrega__date__lte=d["hasta"])
        if d.get("productor"):
            qs = qs.filter(productor=d["productor"])
    totales = qs.aggregate(kilos=Sum("kilos_netos"), importe=Sum("importe"))
    # Las anulaciones se muestran aparte, para que se note si alguien anula demasiado
    anulados = Comprobante.objects.filter(estado="anulado").select_related("productor", "anulado_por", "autorizado_anulacion_por")
    anticipos_anulados = Anticipo.objects.filter(estado="anulado").select_related("productor", "anulado_por", "autorizado_anulacion_por")
    if form.is_valid():
        d = form.cleaned_data
        if d.get("desde"):
            anulados = anulados.filter(fecha_anulacion__date__gte=d["desde"])
            anticipos_anulados = anticipos_anulados.filter(fecha_anulacion__date__gte=d["desde"])
        if d.get("hasta"):
            anulados = anulados.filter(fecha_anulacion__date__lte=d["hasta"])
            anticipos_anulados = anticipos_anulados.filter(fecha_anulacion__date__lte=d["hasta"])
        if d.get("productor"):
            anulados = anulados.filter(productor=d["productor"])
            anticipos_anulados = anticipos_anulados.filter(productor=d["productor"])
    return render(request, "acopio/listado.html", {
        "form": form, "comprobantes": qs.order_by("fecha_entrega"), "totales": totales,
        "anulados": anulados.order_by("fecha_anulacion"), "anticipos_anulados": anticipos_anulados.order_by("fecha_anulacion"),
    })


@login_required
def saldos(request):
    """Productores con saldo pendiente, ordenados por vencimiento (HU16)."""
    exigir_rol(request.user, VER_CUENTAS)
    campania = Campania.actual()
    return render(request, "acopio/saldos.html", {"campania": campania, "filas": saldos_pendientes(campania) if campania else []})
