from django import forms
from django.utils import timezone
from productores.models import Producto, Productor
from .models import Anticipo


class ComprobanteForm(forms.Form):
    productor = forms.ModelChoiceField(queryset=Productor.objects.filter(activo=True), help_text="Solo aparecen los productores activos.")
    procedencia = forms.CharField(max_length=80, required=False, help_text="Si la dejás vacía se usa la localidad del productor.")
    producto = forms.ModelChoiceField(queryset=Producto.objects.filter(activo=True))
    kilos_brutos = forms.DecimalField(max_digits=10, decimal_places=2, min_value=0.01)
    tara = forms.DecimalField(max_digits=10, decimal_places=2, min_value=0, initial=0)
    humedad = forms.DecimalField(label="Humedad (%)", max_digits=5, decimal_places=2, min_value=0, max_value=100)
    carga_diferida = forms.BooleanField(required=False, label="Carga diferida (comprobante hecho en papel)")
    numero_papel = forms.CharField(max_length=20, required=False, label="Número del comprobante en papel")
    fecha_entrega = forms.DateTimeField(required=False, label="Fecha y hora real de la entrega",
                                        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}),
                                        input_formats=["%Y-%m-%dT%H:%M", "%d/%m/%Y %H:%M"])

    def clean(self):
        datos = super().clean()
        brutos, tara = datos.get("kilos_brutos"), datos.get("tara")
        if brutos is not None and tara is not None and tara >= brutos:
            self.add_error("tara", "La tara tiene que ser menor que los kilos brutos.")
        if datos.get("carga_diferida"):
            if not datos.get("numero_papel"):
                self.add_error("numero_papel", "Indicá el número del comprobante en papel.")
            if not datos.get("fecha_entrega"):
                self.add_error("fecha_entrega", "Indicá cuándo fue la entrega.")
            elif datos["fecha_entrega"] > timezone.now():
                self.add_error("fecha_entrega", "La fecha de la entrega no puede ser futura.")
        if not datos.get("procedencia") and datos.get("productor"):
            datos["procedencia"] = datos["productor"].localidad
        return datos


class AnulacionForm(forms.Form):
    """Pide el motivo y la autorización de Gerencia (usuario y clave de otra persona)."""

    motivo = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), min_length=5, label="Motivo de la anulación")
    autoriza_usuario = forms.CharField(label="Usuario de Gerencia que autoriza", max_length=150)
    autoriza_clave = forms.CharField(label="Clave de Gerencia", widget=forms.PasswordInput, strip=False)

    def __init__(self, *args, request=None, **kwargs):
        self.request = request
        super().__init__(*args, **kwargs)
        self.autoriza = None

    def clean(self):
        from django.contrib.auth import authenticate
        from cuentas.permisos import AUTORIZAR_ANULACIONES, tiene_rol
        datos = super().clean()
        if datos.get("autoriza_usuario") and datos.get("autoriza_clave"):
            usuario = authenticate(self.request, username=datos["autoriza_usuario"], password=datos["autoriza_clave"])
            if usuario is None or not tiene_rol(usuario, AUTORIZAR_ANULACIONES):
                raise forms.ValidationError("La autorización no es válida: tiene que ser un usuario de Gerencia con su clave.")
            if self.request is not None and usuario.pk == self.request.user.pk:
                raise forms.ValidationError("La anulación la autoriza otra persona, no quien la pide.")
            self.autoriza = usuario
        return datos


class AnticipoForm(forms.ModelForm):
    confirmar_repetido = forms.BooleanField(required=False, label="Sí, es un anticipo distinto aunque coincidan productor, fecha e importe")

    class Meta:
        model = Anticipo
        fields = ("productor", "fecha", "importe", "autorizado_por", "observacion")
        widgets = {"fecha": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["productor"].queryset = Productor.objects.filter(activo=True)
        self.fields["fecha"].initial = timezone.localdate()

    def clean(self):
        from .services import anticipo_repetido
        datos = super().clean()
        p, f, i = datos.get("productor"), datos.get("fecha"), datos.get("importe")
        if f and f > timezone.localdate():
            self.add_error("fecha", "La fecha del anticipo no puede ser futura.")
        if p and f and i and anticipo_repetido(p, f, i) and not datos.get("confirmar_repetido"):
            raise forms.ValidationError("Ya hay un anticipo igual para este productor en esa fecha. Si es otro anticipo, marcá la confirmación.")
        return datos


class PeriodoForm(forms.Form):
    desde = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    hasta = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    productor = forms.ModelChoiceField(queryset=Productor.objects.all(), required=False)

    def clean(self):
        datos = super().clean()
        if datos.get("desde") and datos.get("hasta") and datos["desde"] > datos["hasta"]:
            raise forms.ValidationError("La fecha «desde» tiene que ser anterior a «hasta».")
        return datos
