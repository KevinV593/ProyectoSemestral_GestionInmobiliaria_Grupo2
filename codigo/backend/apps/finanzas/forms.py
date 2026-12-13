from decimal import Decimal

from django import forms

from apps.propiedades.forms_portal import FormularioPortalMixin
from apps.propiedades.models import Propiedad
from .models import ConfiguracionComision, InformeExterno, Movimiento, ReservaExterna


class SeleccionMesForm(FormularioPortalMixin, forms.Form):
    mes = forms.DateField(
        input_formats=["%Y-%m"], widget=forms.DateInput(format="%Y-%m", attrs={"type": "month"})
    )


class SeleccionPeriodoForm(SeleccionMesForm):
    propiedad = forms.ModelChoiceField(queryset=Propiedad.objects.all())
    field_order = ("propiedad", "mes")


class MovimientoForm(FormularioPortalMixin, forms.ModelForm):
    propiedad = forms.ModelChoiceField(queryset=Propiedad.objects.all())

    class Meta:
        model = Movimiento
        fields = ("propiedad", "fecha", "tipo", "concepto", "monto", "comprobante")
        widgets = {"fecha": forms.DateInput()}


class EditarMovimientoForm(MovimientoForm):
    propiedad = None

    class Meta(MovimientoForm.Meta):
        fields = ("fecha", "tipo", "concepto", "monto", "comprobante")
        widgets = {"fecha": forms.DateInput(), "comprobante": forms.FileInput()}


class ConfiguracionComisionForm(FormularioPortalMixin, forms.Form):
    propiedad = forms.ModelChoiceField(queryset=Propiedad.objects.all())
    porcentaje = forms.TypedChoiceField(choices=ConfiguracionComision._meta.get_field("porcentaje").choices, coerce=Decimal)


class CalcularComisionForm(SeleccionPeriodoForm):
    base = forms.DecimalField(label="Base pactada", min_value=0, max_digits=14, decimal_places=2)
    base_confirmada = forms.BooleanField(label="Confirmo que la base corresponde al acuerdo del inmueble")


class CerrarPeriodoForm(SeleccionPeriodoForm):
    confirmar = forms.BooleanField(label="Confirmo el cierre del período y el bloqueo de cambios")


class InformeExternoForm(SeleccionPeriodoForm, forms.ModelForm):
    reservas = forms.JSONField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = InformeExterno
        fields = ("propiedad", "mes", "administrador", "monto_total", "respaldo")

    def clean_reservas(self):
        filas = self.cleaned_data["reservas"]
        if filas is None:
            return []
        if not isinstance(filas, list) or len(filas) > 100:
            raise forms.ValidationError("Ingresa un máximo de 100 reservas por informe.")
        reservas = []
        for indice, fila in enumerate(filas, 1):
            if not isinstance(fila, dict):
                raise forms.ValidationError(f"La reserva {indice} es inválida.")
            formulario = DetalleReservaExternaForm(fila)
            if not formulario.is_valid():
                errores = " ".join(str(error) for campo in formulario.errors.values() for error in campo)
                raise forms.ValidationError(f"Reserva {indice}: {errores}")
            reservas.append(formulario.cleaned_data)
        return reservas


class ReservaExternaForm(FormularioPortalMixin, forms.ModelForm):
    class Meta:
        model = ReservaExterna
        fields = ("informe", "plataforma", "entrada", "salida", "monto")
        widgets = {"entrada": forms.DateInput(), "salida": forms.DateInput()}

    def clean(self):
        datos = super().clean()
        entrada, salida = datos.get("entrada"), datos.get("salida")
        if entrada and salida and salida < entrada:
            self.add_error("salida", "La salida debe ser igual o posterior a la entrada.")
        return datos


class DetalleReservaExternaForm(ReservaExternaForm):
    class Meta(ReservaExternaForm.Meta):
        exclude = ("informe",)
