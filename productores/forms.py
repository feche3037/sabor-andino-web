import re
from django import forms
from .models import Producto, Productor


class ProductorForm(forms.ModelForm):
    class Meta:
        model = Productor
        fields = ("nombre", "apellido", "dni_cuit", "localidad", "direccion", "celular")
        help_texts = {"dni_cuit": "Podés escribirlo con o sin guiones."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Se valida después de sacar guiones y puntos (clean_dni_cuit)
        self.fields["dni_cuit"].validators = []
        self.fields["dni_cuit"].max_length = 15
        self.fields["dni_cuit"].widget.attrs["maxlength"] = 15

    def clean_nombre(self):
        return self.cleaned_data["nombre"].strip().title()

    def clean_apellido(self):
        return self.cleaned_data["apellido"].strip().title()

    def clean_dni_cuit(self):
        valor = self.cleaned_data["dni_cuit"].strip().replace("-", "").replace(".", "")
        if not re.fullmatch(r"\d{7,11}", valor):
            raise forms.ValidationError("Ingresá solo números: 7 u 8 para DNI, 11 para CUIT.")
        if Productor.objects.filter(dni_cuit=valor).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Ya hay un productor registrado con ese DNI o CUIT.")
        return valor


class ProductoForm(forms.ModelForm):
    class Meta:
        model = Producto
        fields = ("nombre", "lote", "presentacion", "activo")

    def clean_nombre(self):
        nombre = self.cleaned_data["nombre"].strip()
        if Producto.objects.filter(nombre__iexact=nombre).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Ya existe un producto con ese nombre.")
        return nombre

    def clean_lote(self):
        return self.cleaned_data["lote"].strip().upper()


class VincularProductoForm(forms.Form):
    producto = forms.ModelChoiceField(queryset=Producto.objects.none(), label="Producto")

    def __init__(self, *args, productor=None, **kwargs):
        super().__init__(*args, **kwargs)
        qs = Producto.objects.filter(activo=True)
        if productor is not None:
            qs = qs.exclude(pk__in=productor.productos.values("pk"))
        self.fields["producto"].queryset = qs
