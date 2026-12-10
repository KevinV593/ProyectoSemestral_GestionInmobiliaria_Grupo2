from decimal import Decimal

from django import forms

from apps.propiedades.documentos import validar_pdf
from apps.propiedades.forms_portal import FormularioPortalMixin
from .models import Contrato


class DocumentoForm(FormularioPortalMixin, forms.Form):
    documento = forms.FileField(label="Contrato notarizado (PDF)", validators=[validar_pdf])
    nueva_fecha_fin = forms.DateField(
        label="Nueva fecha de fin", required=False, widget=forms.DateInput(),
        help_text="Déjala en blanco para conservar la vigencia actual.",
    )


class ContratoForm(FormularioPortalMixin, forms.ModelForm):
    documento = forms.FileField(label="Contrato notarizado (PDF)", validators=[validar_pdf])
    amoblado = forms.TypedChoiceField(
        label="¿Se entrega amoblado?",
        choices=(("no", "No"), ("si", "Sí")),
        coerce=lambda valor: valor == "si",
        required=False,
        empty_value=False,
        initial="no",
    )

    class Meta:
        model = Contrato
        fields = ("propiedad", "modalidad", "contraparte", "inicio", "fin", "monto_anticresis", "plazo_meses", "amoblado")
        labels = {"inicio": "Fecha de inicio", "fin": "Fecha de fin"}
        help_texts = {"monto_anticresis": "En renta fija este importe es cero."}
        widgets = {"inicio": forms.DateInput(), "fin": forms.DateInput()}

    def clean(self):
        datos = super().clean()
        inicio, fin = datos.get("inicio"), datos.get("fin")
        if inicio and fin and fin < inicio:
            self.add_error("fin", "La fecha de fin debe ser igual o posterior al inicio.")
        if datos.get("modalidad") == "anticresis":
            if not datos.get("monto_anticresis") or datos["monto_anticresis"] <= 0:
                self.add_error("monto_anticresis", "Ingresa el monto inicial de la anticresis.")
            if not datos.get("plazo_meses"):
                self.add_error("plazo_meses", "Ingresa un plazo de al menos un mes.")
        elif datos.get("modalidad") == "renta_fija":
            if datos.get("monto_anticresis") not in (None, Decimal("0")):
                self.add_error("monto_anticresis", "En renta fija, el monto de anticresis debe ser cero.")
            elif "monto_anticresis" not in self.errors:
                datos["monto_anticresis"] = Decimal("0")
            datos["plazo_meses"] = None
        else:
            datos["monto_anticresis"] = None
            datos["plazo_meses"] = None
        return datos


class ContratoEnAltaForm(ContratoForm):
    class Meta(ContratoForm.Meta):
        fields = tuple(campo for campo in ContratoForm.Meta.fields if campo != "propiedad")

    def __init__(self, *args, estado_propiedad=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.modalidad_heredada = (
            estado_propiedad if estado_propiedad in dict(self.fields["modalidad"].choices) else None
        )
        if self.is_bound and self.modalidad_heredada:
            campo = self.add_prefix("modalidad")
            if not self.data.get(campo):
                self.data = self.data.copy()
                self.data[campo] = self.modalidad_heredada

    def clean(self):
        datos = super().clean()
        modalidad = datos.get("modalidad")
        if modalidad and self.modalidad_heredada and modalidad != self.modalidad_heredada:
            self.add_error("modalidad", "La modalidad del contrato debe coincidir con la de la propiedad.")
        return datos


class InspeccionForm(FormularioPortalMixin, forms.ModelForm):
    class Meta:
        model = Contrato
        fields = ("inspeccion", "estado_devolucion")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            campo.required = True
