from django import forms
from django.core.exceptions import ValidationError
from django.db.models.deletion import ProtectedError
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.views.generic import TemplateView
from django.utils.functional import cached_property

from apps.contratos.services import url_inventario_amoblado
from apps.propiedades.documentos import guardar_con_pdf
from apps.propiedades.portal import OperacionPortafolioView, PortafolioMixin
from .forms import BienForm, IncidenciaForm, InventarioForm, ZonaForm
from .models import Bien, Incidencia, Inventario, Zona


def id_consulta(valor):
    if valor.isascii() and valor.isdecimal() and len(valor) <= 18:
        return int(valor)
    return None


class InventarioView(PortafolioMixin, TemplateView):
    permiso = "inventario.view_inventario"
    template_name = "inventario/listado.html"

    def get_context_data(self, **kwargs):
        filtro, propiedad = self.filtro_inmueble()
        zonas = Zona.objects.filter(inventario__propiedad__in=self.inmuebles()).select_related("inventario__propiedad")
        incidencias = Incidencia.objects.filter(propiedad__in=self.inmuebles()).select_related("propiedad", "bien__zona")
        if propiedad:
            zonas = zonas.filter(inventario__propiedad=propiedad)
            incidencias = incidencias.filter(propiedad=propiedad)
        inventario_amoblado = None
        solicitado = id_consulta(self.request.GET.get("inventario", ""))
        if propiedad:
            inventarios = Inventario.objects.filter(propiedad=propiedad, contrato__amoblado=True)
            inventario_amoblado = (
                inventarios.filter(pk=solicitado).first() if solicitado else inventarios.order_by("-pk").first()
            )
        if inventario_amoblado and solicitado:
            zonas = zonas.filter(inventario=inventario_amoblado)
        zona_id = id_consulta(self.request.GET.get("zona", ""))
        zona = zonas.filter(pk=zona_id).first() if zona_id else None
        bienes = Bien.objects.filter(zona__in=zonas).select_related("zona__inventario__propiedad")
        if zona:
            bienes = bienes.filter(zona=zona)
            incidencias = incidencias.filter(bien__zona=zona)
        return super().get_context_data(
            seccion="inventario", filtro=filtro, propiedad=propiedad, zonas=zonas, zona=zona,
            pestana="danos" if self.request.GET.get("pestana") == "danos" else "bienes",
            bienes=bienes.order_by("zona__nombre", "nombre"), incidencias=incidencias,
            inventario_amoblado=inventario_amoblado,
            confirmar_registro=bool(solicitado and inventario_amoblado),
            agregar_zona_amoblada=self.request.user.rol == "propietario" and inventario_amoblado is not None,
            agregar_bien_amoblado=(
                self.request.user.rol == "propietario" and inventario_amoblado is not None
                and inventario_amoblado.zonas.exists()
            ),
            mostrar_incidencias=(
                self.request.user.rol == "propietario" or self.request.user.has_perm("inventario.view_incidencia")
            ),
            **kwargs,
        )


class AltaInventarioView(OperacionPortafolioView):
    seccion = "inventario"

    def guardar(self, datos):
        self.form_class._meta.model.objects.create(**datos)
        return reverse("inventario:listado")

    def volver_inventario(self, inventario):
        if inventario.contrato_id and inventario.contrato.amoblado:
            return url_inventario_amoblado(inventario.contrato)
        return reverse("inventario:listado")


class NuevaIncidenciaView(AltaInventarioView):
    permiso = "inventario.add_incidencia"
    form_class = IncidenciaForm
    titulo = "Registrar incidencia"
    campos_propiedad = {"propiedad": "pk", "bien": "zona__inventario__propiedad"}

    def guardar(self, datos):
        guardar_con_pdf(Incidencia(**datos), "factura")
        return reverse("inventario:listado")


class NuevoInventarioView(AltaInventarioView):
    permiso = "inventario.add_inventario"
    form_class = InventarioForm
    titulo = "Nuevo inventario"
    campos_propiedad = {"propiedad": "pk", "contrato": "propiedad"}


class AltaBienAmobladoView(AltaInventarioView):
    alta_propietario = True
    campo_inventario = ""
    filtro_amoblado = ""

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        campo = form.fields[self.campo_inventario]
        if self.request.user.rol == "propietario" and not self.request.user.has_perm(self.permiso):
            campo.queryset = campo.queryset.filter(**{self.filtro_amoblado: True})
        return form

class NuevaZonaView(AltaBienAmobladoView):
    permiso = "inventario.add_zona"
    form_class = ZonaForm
    titulo = "Agregar zona"
    campos_propiedad = {"inventario": "propiedad"}
    campo_inventario = "inventario"
    filtro_amoblado = "contrato__amoblado"

    def get_initial(self):
        return {"inventario": id_consulta(self.request.GET.get("inventario", ""))}

    def guardar(self, datos):
        zona = Zona.objects.create(**datos)
        return self.volver_inventario(zona.inventario)


class NuevoBienView(AltaBienAmobladoView):
    permiso = "inventario.add_bien"
    form_class = BienForm
    titulo = "Agregar cosa"
    campos_propiedad = {"zona": "inventario__propiedad"}
    campo_inventario = "zona"
    filtro_amoblado = "inventario__contrato__amoblado"

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        inventario = id_consulta(self.request.GET.get("inventario", ""))
        if inventario:
            form.fields["zona"].queryset = form.fields["zona"].queryset.filter(inventario_id=inventario)
            opciones = list(form.fields["zona"].queryset.values_list("pk", flat=True)[:2])
            if len(opciones) == 1:
                form.initial["zona"] = opciones[0]
        form.nombres_cosas = sorted({
            "Cama", "Mesa", "Silla", "Sofá", "Armario", "Refrigerador",
            *Bien.objects.filter(zona__in=form.fields["zona"].queryset)
            .values_list("nombre", flat=True).distinct(),
        })
        return form

    def guardar(self, datos):
        bien = Bien.objects.create(**datos)
        return self.volver_inventario(bien.zona.inventario)


class CosaExistenteMixin:
    @cached_property
    def cosa(self):
        cosas = Bien.objects.filter(zona__inventario__propiedad__in=self.inmuebles())
        if self.request.user.rol == "propietario":
            cosas = cosas.filter(zona__inventario__contrato__amoblado=True)
        return get_object_or_404(cosas.select_related("zona__inventario__contrato"), pk=self.kwargs["pk"])

    def propiedades_de_operacion(self, datos):
        yield self.cosa.zona.inventario.propiedad_id


class EditarBienView(CosaExistenteMixin, NuevoBienView):
    permiso = "inventario.change_bien"
    titulo = "Editar cosa"

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(), "instance": self.cosa}

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        form.fields["zona"].queryset = form.fields["zona"].queryset.filter(
            inventario_id=self.cosa.zona.inventario_id,
        )
        return form

    def guardar(self, datos):
        for campo, valor in datos.items():
            setattr(self.cosa, campo, valor)
        self.cosa.save(update_fields=datos.keys())
        return self.volver_inventario(self.cosa.zona.inventario)


class EliminarBienView(CosaExistenteMixin, AltaInventarioView):
    alta_propietario = True
    permiso = "inventario.delete_bien"
    titulo = "Eliminar cosa"
    form_class = forms.Form

    def get_context_data(self, **kwargs):
        return super().get_context_data(confirmar_eliminacion=self.cosa, **kwargs)

    def guardar(self, datos):
        inventario = self.cosa.zona.inventario
        try:
            self.cosa.delete()
        except ProtectedError as error:
            raise ValidationError("Esta cosa tiene daños registrados y no se puede eliminar.") from error
        return self.volver_inventario(inventario)


class DescargarFacturaView(PortafolioMixin, TemplateView):
    permiso = "inventario.view_incidencia"

    def get(self, request, pk):
        incidencia = get_object_or_404(Incidencia, pk=pk, factura__gt="", propiedad__in=self.inmuebles())
        return FileResponse(incidencia.factura.open("rb"), as_attachment=True,
                            filename=f"factura-{pk}.pdf", content_type="application/pdf")
