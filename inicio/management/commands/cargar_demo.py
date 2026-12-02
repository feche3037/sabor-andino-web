"""Datos ficticios de Sabor Andino: al menos 10 registros en cada tabla del sistema."""

from datetime import date, datetime, time, timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Max
from django.utils import timezone
from acopio.models import Anticipo, Comprobante
from acopio.services import anular_comprobante, calcular
from precios.models import Campania, PrecioReferencia
from productores.models import Producto, Productor, ProductorProducto

# nombre, lote, presentación, precio 2026, precio 2025
PRODUCTOS = [
    ("Pimentón", "L-2026-001", "Vaina seca, bolsa de 25 kg", "2850.00", "2300.00"),
    ("Ají molido", "L-2026-002", "Vaina seca, bolsa de 25 kg", "3100.00", "2550.00"),
    ("Comino", "L-2026-003", "Semilla, bolsa de 20 kg", "4200.00", "3500.00"),
    ("Orégano", "L-2026-004", "Hoja seca, bolsa de 10 kg", "3900.00", "3200.00"),
    ("Anís", "L-2026-005", "Semilla, bolsa de 20 kg", "4600.00", "3800.00"),
    ("Coriandro", "L-2026-006", "Semilla, bolsa de 20 kg", "2700.00", "2200.00"),
    ("Ají quitucho", "L-2026-007", "Fruto seco, bolsa de 10 kg", "5200.00", "4300.00"),
    ("Tomillo", "L-2026-008", "Hoja seca, bolsa de 10 kg", "4100.00", "3400.00"),
    ("Laurel", "L-2026-009", "Hoja seca, bolsa de 10 kg", "2400.00", "1950.00"),
    ("Cedrón", "L-2026-010", "Hoja seca, bolsa de 5 kg", "3600.00", "2950.00"),
]
# nombre, apellido, DNI/CUIT, localidad, celular, productos que entrega
PRODUCTORES = [
    ("Rosa", "Guanuco", "90000001", "Cachi", "3868401101", ["Pimentón", "Comino"]),
    ("Julio", "Tolaba", "90000002", "Payogasta", "3868401102", ["Pimentón"]),
    ("Ana", "Mamaní", "90000003", "Seclantás", "3868401103", ["Ají molido", "Orégano"]),
    ("Ramón", "Cruz", "90000004", "Cachi", "3868401104", ["Pimentón", "Ají quitucho"]),
    ("Elena", "Choque", "90000005", "Molinos", "3868401105", ["Comino", "Anís"]),
    ("Víctor", "Vilte", "90000006", "San Carlos", "3868401106", ["Coriandro", "Comino"]),
    ("Sara", "Liendro", "90000007", "Payogasta", "3868401107", ["Orégano", "Tomillo"]),
    ("Pedro", "Quispe", "90000008", "Seclantás", "3868401108", ["Ají molido", "Pimentón"]),
    ("Marta", "Gutiérrez", "90000009", "Cachi", "3868401109", ["Laurel", "Cedrón"]),
    ("Hugo", "Copa", "90000010", "Molinos", "3868401110", ["Anís", "Coriandro"]),
    ("Lidia", "Aramayo", "90000011", "San Carlos", "3868401111", ["Tomillo", "Orégano"]),
    ("Ernesto", "Sajama", "90000012", "Cachi", "3868401112", ["Pimentón", "Cedrón"]),
]
# usuario, nombre, apellido, rol, puesto
USUARIOS = [
    ("gerencia.demo", "Carlos", "Arias", "gerencia", "Socio gerente"),
    ("admin.demo", "Lucía", "Fernández", "administracion", "Encargada de Administración"),
    ("admin2.demo", "Paula", "Ríos", "administracion", "Auxiliar administrativa"),
    ("compras.demo", "Diego", "Sosa", "compras", "Responsable de Compras y Acopio"),
    ("compras2.demo", "Martín", "Ibarra", "compras", "Auxiliar de Compras"),
    ("acopio.demo", "Raúl", "Cardozo", "acopiador", "Acopiador de Cachi"),
    ("acopio2.demo", "Silvia", "Paz", "acopiador", "Acopiadora de Payogasta"),
    ("acopio3.demo", "Jorge", "Lamas", "acopiador", "Acopiador de Seclantás"),
    ("acopio4.demo", "Nora", "Vargas", "acopiador", "Acopiadora de Molinos"),
    ("acopio5.demo", "Luis", "Tapia", "acopiador", "Acopiador de San Carlos"),
]


class Command(BaseCommand):
    help = (
        "Agrega datos ficticios de Sabor Andino (10 campañas, 10 productos con precio, 12 productores, "
        "comprobantes, anticipos y, con --clave, 10 usuarios de ejemplo). No modifica registros existentes "
        "y se puede repetir sin duplicar."
    )

    def add_arguments(self, parser):
        parser.add_argument("--usuario", required=True, help="Nombre del administrador existente")
        parser.add_argument("--clave", help="Contraseña para los 10 usuarios de ejemplo (si no se indica, no se crean)")

    @transaction.atomic
    def handle(self, *args, **options):
        Usuario = get_user_model()
        try:
            admin = Usuario.objects.get(username=options["usuario"], is_superuser=True, is_active=True)
        except Usuario.DoesNotExist:
            raise CommandError("Primero creá un administrador con createsuperuser.")

        # Usuarios de ejemplo, uno o más por rol
        por_rol = {}
        if options.get("clave"):
            try:
                validate_password(options["clave"])
            except ValidationError as error:
                raise CommandError("La clave no cumple las reglas: " + " ".join(error.messages))
            for username, nombre, apellido, rol, puesto in USUARIOS:
                usuario = Usuario.objects.filter(username=username).first()
                if not usuario:
                    usuario = Usuario.objects.create_user(
                        username, f"{username}@saborandino.example", options["clave"], first_name=nombre,
                        last_name=apellido, rol=rol, puesto=puesto, estado="aprobado", is_active=True,
                    )
                por_rol.setdefault(rol, usuario)
        compras = por_rol.get("compras", admin)
        acopio = por_rol.get("acopiador", admin)
        gerencia = por_rol.get("gerencia", admin)

        # Campañas 2017 a 2026; la vigente es la 2026 (salvo que ya haya otra vigente)
        for anio in range(2017, 2027):
            Campania.objects.get_or_create(anio=anio)
        campania = Campania.objects.filter(vigente=True).first()
        if campania is None:
            campania = Campania.objects.get(anio=2026)
            campania.vigente = True
            campania.save(update_fields=["vigente"])
        anterior = Campania.objects.filter(anio=campania.anio - 1).first()

        # Productos con lote y precio de referencia (campaña vigente y la anterior)
        productos = {}
        for nombre, lote, presentacion, precio, precio_ant in PRODUCTOS:
            producto = Producto.objects.filter(nombre__iexact=nombre).first() or Producto.objects.create(
                nombre=nombre, lote=lote, presentacion=presentacion
            )
            productos[nombre] = producto
            PrecioReferencia.objects.get_or_create(
                campania=campania, producto=producto, defaults={"precio_kg": Decimal(precio), "fijado_por": gerencia}
            )
            if anterior:
                PrecioReferencia.objects.get_or_create(
                    campania=anterior, producto=producto, defaults={"precio_kg": Decimal(precio_ant), "fijado_por": gerencia}
                )

        # Productores y productos que entregan
        productores = []
        for nombre, apellido, dni, localidad, celular, entrega in PRODUCTORES:
            productor = Productor.objects.filter(dni_cuit=dni).first()
            if not productor:
                productor = Productor.objects.create(
                    nombre=nombre, apellido=apellido, dni_cuit=dni, localidad=localidad, celular=celular,
                    creado_por=compras, actualizado_por=compras,
                )
            productores.append((productor, entrega))
            for p in entrega:
                ProductorProducto.objects.get_or_create(productor=productor, producto=productos[p])

        # Comprobantes de la campaña vigente (solo si hay menos de 10)
        if Comprobante.objects.filter(campania=campania).count() < 10:
            self._comprobantes(campania, productores, productos, acopio, compras)

        # Anticipos de la campaña vigente (solo si hay menos de 10)
        if Anticipo.objects.filter(campania=campania).count() < 10:
            hoy = timezone.localdate()
            for i, (productor, _) in enumerate(productores):
                Anticipo.objects.create(
                    campania=campania, productor=productor, fecha=hoy - timedelta(days=12 + i * 9),
                    importe=Decimal(150000 + i * 25000), autorizado_por="Diego Sosa (Compras)",
                    observacion="Anticipo en efectivo en el centro de acopio", registrado_por=compras,
                )

        tablas = {
            "Usuarios": Usuario.objects.count(), "Campañas": Campania.objects.count(),
            "Productos": Producto.objects.count(), "Precios de referencia": PrecioReferencia.objects.count(),
            "Productores": Productor.objects.count(), "Productor–producto": ProductorProducto.objects.count(),
            "Comprobantes": Comprobante.objects.count(), "Anticipos": Anticipo.objects.count(),
        }
        for nombre, cantidad in tablas.items():
            self.stdout.write(f"  {nombre}: {cantidad}")
        if not options.get("clave"):
            self.stdout.write("  (Para crear los 10 usuarios de ejemplo, repetí el comando con --clave UNA_CLAVE)")
        self.stdout.write(self.style.SUCCESS("Datos ficticios disponibles; los registros existentes se conservaron."))

    def _comprobantes(self, campania, productores, productos, acopio, compras):
        """Entregas repartidas entre marzo y la semana pasada; algunas con carga diferida y una anulada."""
        Campania.objects.select_for_update().filter(pk=campania.pk).first()
        correlativo = Comprobante.objects.filter(campania=campania).aggregate(m=Max("correlativo"))["m"] or 0
        hoy = timezone.localdate()
        inicio = date(campania.anio, 3, 2) if date(campania.anio, 3, 2) < hoy else hoy - timedelta(days=200)
        papel = 100
        creados = []
        for i in range(24):
            productor, entrega = productores[i % len(productores)]
            producto = productos[entrega[i % len(entrega)]]
            precio = PrecioReferencia.objects.get(campania=campania, producto=producto)
            dia = min(inicio + timedelta(days=i * 9), hoy - timedelta(days=3))
            fecha = timezone.make_aware(datetime.combine(dia, time(9 + i % 7, 15)))
            brutos = Decimal(180 + (i * 37) % 420)
            tara = Decimal(6 + i % 5)
            netos, importe, fecha_pago = calcular(brutos, tara, precio.precio_kg, fecha)
            diferida = i % 4 == 3
            papel += 1 if diferida else 0
            correlativo += 1
            creados.append(Comprobante.objects.create(
                numero=f"{campania.anio}-{correlativo:05d}", campania=campania, correlativo=correlativo,
                productor=productor, procedencia=productor.localidad, producto=producto,
                precio_referencia=precio, precio_kg=precio.precio_kg, kilos_brutos=brutos, tara=tara,
                kilos_netos=netos, humedad=Decimal(8 + i % 6), importe=importe, fecha_entrega=fecha,
                fecha_pago=fecha_pago, carga_diferida=diferida, numero_papel=f"P-{papel:04d}" if diferida else "",
                registrado_por=acopio,
            ))
        autoriza = get_user_model().objects.filter(rol="gerencia", is_active=True).first() or get_user_model().objects.filter(is_superuser=True).first()
        if autoriza.pk == compras.pk:
            return
        anular_comprobante(comprobante_id=creados[5].pk, usuario=compras, autoriza=autoriza,
                           motivo="Se cargó el producto equivocado; se volvió a registrar.")
