from django.contrib.auth.views import LoginView
from django.db import IntegrityError, transaction
from django.shortcuts import redirect
from django.urls import reverse
from django.views.generic import FormView, RedirectView

from .forms import AccesoForm, RegistroPropietarioForm
from .models import Usuario


def destino_portal(usuario):
    if not usuario.is_authenticated:
        return reverse("usuarios:acceso")
    if usuario.rol == Usuario.Rol.CONTADOR:
        return reverse("reportes:consolidado")
    return reverse("propiedades:listado")


class InicioView(RedirectView):
    def get_redirect_url(self, *args, **kwargs):
        return destino_portal(self.request.user)


class AccesoView(LoginView):
    authentication_form = AccesoForm
    template_name = "usuarios/acceso.html"

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            registro_creado=self.request.session.pop("registro_creado", False), **kwargs,
        )

    def get_success_url(self):
        if self.request.user.rol == Usuario.Rol.CONTADOR:
            return destino_portal(self.request.user)
        return super().get_success_url()


class RegistroPropietarioView(FormView):
    form_class = RegistroPropietarioForm
    template_name = "usuarios/acceso.html"
    http_method_names = ["post"]

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto.update(registro_form=contexto["form"], form=AccesoForm())
        return contexto

    def form_valid(self, form):
        datos = form.cleaned_data
        try:
            with transaction.atomic():
                Usuario.objects.create_user(
                    email=datos["email"], cedula=datos["cedula"], password=datos["clave"],
                    first_name=datos["nombres"], last_name=datos["apellidos"],
                    rol=Usuario.Rol.PROPIETARIO,
                )
        except IntegrityError:
            if Usuario.objects.filter(email=datos["email"]).exists() or Usuario.objects.filter(cedula=datos["cedula"]).exists():
                form.add_error(None, "El correo o la cédula ya están registrados.")
                return self.form_invalid(form)
            raise
        self.request.session["registro_creado"] = True
        return redirect(reverse("usuarios:acceso") + "#confirmacion-registro")
