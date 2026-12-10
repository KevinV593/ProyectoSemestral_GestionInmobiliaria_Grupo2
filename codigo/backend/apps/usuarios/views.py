from django.contrib.auth.views import LoginView
from django.urls import reverse
from django.views.generic import RedirectView

from .forms import AccesoForm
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

    def get_success_url(self):
        if self.request.user.rol == Usuario.Rol.CONTADOR:
            return destino_portal(self.request.user)
        return super().get_success_url()
