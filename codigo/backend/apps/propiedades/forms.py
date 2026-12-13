from django import forms
from django.utils import timezone

from apps.usuarios.models import Usuario
from .forms_portal import FormularioPortalMixin
from .models import Propiedad, Titularidad


class EditarPropiedadForm(forms.ModelForm):
    tipo_propiedad = forms.ChoiceField(label="Tipo de propiedad")

    class Meta:
        model = Propiedad
        fields = (
            "nombre",
            "direccion",
            "tipo_propiedad",
            "superficie_m2",
            "anio_adquisicion",
            "valor_adquisicion",
            "infraestructura",
        )
        labels = {
            "superficie_m2": "Superficie (m²)",
        }
        widgets = {"infraestructura": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        opciones = [("", "Selecciona un tipo"), *Propiedad.Tipo.choices]
        tipo_actual = self.instance.tipo_propiedad
        if self.instance.pk and tipo_actual and tipo_actual not in Propiedad.Tipo.values:
            opciones.append((tipo_actual, tipo_actual))
        self.fields["tipo_propiedad"].choices = opciones
        for campo in self.fields.values():
            campo.widget.attrs["class"] = (
                "form-select" if isinstance(campo.widget, forms.Select) else "form-control"
            )


class NuevaPropiedadForm(EditarPropiedadForm):
    class Meta(EditarPropiedadForm.Meta):
        fields = (*EditarPropiedadForm.Meta.fields, "estado")


class EstadoPropiedadForm(FormularioPortalMixin, forms.Form):
    estado = forms.ChoiceField(choices=Propiedad.Estado.choices)


class TitularidadForm(FormularioPortalMixin, forms.Form):
    propietario = forms.ModelChoiceField(queryset=Usuario.objects.filter(rol=Usuario.Rol.PROPIETARIO, is_active=True))
    fecha_inicio = forms.DateField(initial=timezone.localdate, widget=forms.DateInput())
    reemplazar = forms.ModelChoiceField(
        queryset=Titularidad.objects.none(), required=False, label="Titular vigente a reemplazar"
    )

    def __init__(self, *args, propiedad, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["reemplazar"].queryset = propiedad.titularidades.filter(fecha_fin__isnull=True)

    def clean(self):
        datos = super().clean()
        fecha = datos.get("fecha_inicio")
        anterior = datos.get("reemplazar")
        if fecha and (fecha > timezone.localdate() or (anterior and fecha < anterior.fecha_inicio)):
            self.add_error("fecha_inicio", "Ingresa una fecha vigente y posterior o igual a la titularidad anterior.")
        return datos
