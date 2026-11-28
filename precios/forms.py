from django import forms
from .models import Campania, PrecioReferencia


class CampaniaForm(forms.ModelForm):
    class Meta:
        model = Campania
        fields = ("anio",)
        labels = {"anio": "Año de la campaña"}


class PrecioForm(forms.ModelForm):
    class Meta:
        model = PrecioReferencia
        fields = ("producto", "precio_kg")

    def __init__(self, *args, campania=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.campania = campania
        from productores.models import Producto
        self.fields["producto"].queryset = Producto.objects.filter(activo=True)
