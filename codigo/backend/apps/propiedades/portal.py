from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.generic import FormView

from apps.usuarios.models import Usuario
from .forms_portal import FiltroInmuebleForm
from .models import Propiedad
from .services import propiedades_visibles


class AdministradorMixin(LoginRequiredMixin, UserPassesTestMixin):
    permiso = None

    def test_func(self):
        usuario = self.request.user
        return usuario.rol == Usuario.Rol.ADMINISTRADOR and (
            self.permiso is None or usuario.has_perm(self.permiso)
        )


class PortafolioMixin(AdministradorMixin):
    """Lectura del propietario limitada a su titularidad vigente."""

    def test_func(self):
        return self.request.user.rol == Usuario.Rol.PROPIETARIO or super().test_func()

    def inmuebles(self):
        return propiedades_visibles(self.request.user)

    def filtro_inmueble(self):
        filtro = FiltroInmuebleForm(self.request.GET or None, inmuebles=self.inmuebles())
        return filtro, filtro.cleaned_data["propiedad"] if filtro.is_valid() else None

    def limitar_formulario(self, form, campos):
        for campo, relacion in campos.items():
            selector = form.fields[campo]
            selector.queryset = selector.queryset.filter(**{f"{relacion}__in": self.inmuebles()})
        return form


class ConsultaFinancieraMixin(PortafolioMixin):
    """Permite al contador consultar el portafolio exclusivamente en vistas financieras."""

    def test_func(self):
        return self.request.user.rol == Usuario.Rol.CONTADOR or super().test_func()

    def inmuebles(self):
        if self.request.user.rol == Usuario.Rol.CONTADOR:
            return Propiedad.objects.all()
        return super().inmuebles()


class OperacionView(AdministradorMixin, FormView):
    template_name = "portal/operacion.html"
    seccion = ""
    titulo = ""

    def get_context_data(self, **kwargs):
        rutas = {
            "propiedades": "propiedades:listado", "contratos": "contratos:listado",
            "inventario": "inventario:listado", "movimientos": "finanzas:movimientos",
            "comisiones": "finanzas:comisiones", "reportes": "reportes:mensual",
        }
        return super().get_context_data(
            seccion=self.seccion, encabezado=self.titulo,
            volver=reverse(rutas[self.seccion]), **kwargs,
        )

    def form_valid(self, form):
        try:
            destino = self.guardar(form.cleaned_data)
        except ValidationError as error:
            form.add_error(None, error)
            return self.form_invalid(form)
        return redirect(destino)


class OperacionPortafolioView(PortafolioMixin, OperacionView):
    campos_propiedad = {}
    alta_propietario = False

    def test_func(self):
        if self.alta_propietario and self.request.user.rol == Usuario.Rol.PROPIETARIO:
            return True
        return super().test_func() and self.request.user.has_perm(self.permiso)

    def get_form(self, form_class=None):
        return self.limitar_formulario(super().get_form(form_class), self.campos_propiedad)

    def propiedades_de_operacion(self, datos):
        for campo, relacion in self.campos_propiedad.items():
            objeto = datos.get(campo)
            if objeto is None:
                continue
            if relacion == "pk":
                yield objeto.pk
                continue
            for paso in relacion.split("__"):
                objeto = getattr(objeto, paso)
            yield objeto.pk

    @transaction.atomic
    def form_valid(self, form):
        if self.request.user.rol == Usuario.Rol.PROPIETARIO:
            ids = set(self.propiedades_de_operacion(form.cleaned_data))
            bloqueadas = list(Propiedad.objects.select_for_update().filter(pk__in=ids).order_by("pk"))
            if ids != set(self.inmuebles().filter(pk__in=[p.pk for p in bloqueadas]).values_list("pk", flat=True)):
                raise PermissionDenied
        return super().form_valid(form)
