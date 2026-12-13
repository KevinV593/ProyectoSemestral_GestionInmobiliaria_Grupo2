from django import forms

from apps.propiedades.forms_portal import FormularioPortalMixin
from .models import Bien, Incidencia, Inventario, Zona


class InventarioForm(FormularioPortalMixin, forms.ModelForm):
    class Meta:
        model = Inventario
        fields = ("propiedad", "contrato")

    def clean(self):
        datos = super().clean()
        contrato, propiedad = datos.get("contrato"), datos.get("propiedad")
        if contrato and propiedad and contrato.propiedad_id != propiedad.pk:
            self.add_error("contrato", "Selecciona un contrato de esta propiedad.")
        return datos


class ZonaForm(FormularioPortalMixin, forms.ModelForm):
    class Meta:
        model = Zona
        fields = ("inventario", "nombre")


class BienForm(FormularioPortalMixin, forms.ModelForm):
    estado = forms.ChoiceField(
        label="Estado de la cosa",
        choices=(("", "Selecciona un estado"), ("Bueno", "Bueno"), ("Regular", "Regular"), ("Malo", "Malo")),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["nombre"].widget.attrs["list"] = "nombres-cosas"
        estado = self.instance.estado
        opciones = self.fields["estado"].choices
        if self.instance.pk and estado and estado not in dict(opciones):
            self.fields["estado"].choices = [*opciones, (estado, estado)]

    class Meta:
        model = Bien
        fields = ("zona", "nombre", "precio", "cantidad", "estado")
        labels = {"nombre": "Nombre de la cosa", "precio": "Precio unitario"}


class IncidenciaForm(FormularioPortalMixin, forms.ModelForm):
    fecha = forms.DateField(label="Fecha del daño", widget=forms.DateInput())

    class Meta:
        model = Incidencia
        fields = ("propiedad", "bien", "fecha", "descripcion", "responsable", "monto", "factura")
        labels = {"bien": "Cosa afectada"}

    def clean(self):
        datos = super().clean()
        bien, propiedad = datos.get("bien"), datos.get("propiedad")
        if bien and propiedad and bien.zona.inventario.propiedad_id != propiedad.pk:
            self.add_error("bien", "Selecciona una cosa de esta propiedad.")
        return datos
