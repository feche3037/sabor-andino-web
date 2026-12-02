from django.contrib.auth.decorators import login_required
from django.db import connection
from django.db.models import Sum
from django.http import JsonResponse
from django.shortcuts import render
from acopio.models import Anticipo, Comprobante
from cuentas.models import Usuario
from cuentas.permisos import GESTIONAR_USUARIOS, tiene_rol
from precios.models import Campania
from productores.models import Productor


@login_required
def home(request):
    campania = Campania.actual()
    comprobantes = Comprobante.objects.filter(campania=campania, estado="registrado")
    return render(
        request,
        "inicio/home.html",
        {
            "campania": campania,
            "productores": Productor.objects.filter(activo=True).count(),
            "comprobantes": comprobantes.count(),
            "kilos": comprobantes.aggregate(s=Sum("kilos_netos"))["s"] or 0,
            "anticipos": Anticipo.objects.filter(campania=campania, estado="registrado").aggregate(s=Sum("importe"))["s"] or 0,
            "pendientes": (
                Usuario.objects.filter(estado="pendiente").count()
                if tiene_rol(request.user, GESTIONAR_USUARIOS)
                else None
            ),
            "recientes": Comprobante.objects.filter(campania=campania).select_related("productor", "producto")[:5],
        },
    )


def salud(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except Exception:
        return JsonResponse({"estado": "no disponible"}, status=503)
    return JsonResponse({"estado": "ok"})
