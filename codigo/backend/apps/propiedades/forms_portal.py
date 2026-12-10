from django import forms

from .models import Propiedad


class FormularioPortalMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            if isinstance(campo.widget, forms.CheckboxInput):
                campo.widget.attrs["class"] = "form-check-input"
            elif isinstance(campo.widget, forms.Select):
                campo.widget.attrs["class"] = "form-select"
            else:
                campo.widget.attrs["class"] = "form-control"
                if isinstance(campo.widget, forms.DateInput):
                    if campo.widget.input_type == "text":
                        campo.widget.input_type = "date"
                    if campo.widget.input_type == "date" and campo.widget.format is None:
                        campo.widget.format = "%Y-%m-%d"


class FiltroInmuebleForm(FormularioPortalMixin, forms.Form):
    propiedad = forms.ModelChoiceField(
        queryset=Propiedad.objects.none(), required=False, empty_label="Todas las propiedades"
    )

    def __init__(self, *args, inmuebles, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["propiedad"].queryset = inmuebles
