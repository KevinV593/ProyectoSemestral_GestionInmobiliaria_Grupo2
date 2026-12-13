from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from .models import Usuario


class RegistroPropietarioForm(forms.Form):
    nombres = forms.CharField(max_length=150)
    apellidos = forms.CharField(max_length=150)
    cedula = forms.RegexField(regex=r"\A[0-9]{10}\Z", max_length=10)
    email = forms.EmailField(max_length=254)
    clave = forms.CharField(min_length=8, strip=False, widget=forms.PasswordInput)
    confirmacion = forms.CharField(strip=False, widget=forms.PasswordInput)

    def clean_email(self):
        return self.cleaned_data["email"].lower()

    def clean(self):
        datos = super().clean()
        clave = datos.get("clave")
        if clave and datos.get("confirmacion") and clave != datos["confirmacion"]:
            self.add_error("confirmacion", "Las contraseñas no coinciden.")
        if clave:
            usuario = Usuario(email=datos.get("email", ""), first_name=datos.get("nombres", ""),
                              last_name=datos.get("apellidos", ""))
            try:
                validate_password(clave, usuario)
            except ValidationError as error:
                self.add_error("clave", error)
        return datos


class AccesoForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {
                "class": "form-control",
                "inputmode": "email",
                "autocomplete": "username",
                "placeholder": "nombre@doma.com",
            }
        )
        self.fields["password"].widget.attrs["class"] = "form-control"

    def clean_username(self):
        return self.cleaned_data["username"].lower()
