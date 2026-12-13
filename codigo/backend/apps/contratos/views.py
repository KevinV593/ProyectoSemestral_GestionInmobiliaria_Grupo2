from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils import timezone
from django.views.generic import TemplateView

from apps.propiedades.portal import OperacionPortafolioView, PortafolioMixin
from .forms import ContratoForm, DocumentoForm, InspeccionForm
from .models import Contrato, VersionContrato
from .services import agregar_version, registrar_contrato, url_inventario_amoblado


class ContratosView(PortafolioMixin, TemplateView):
    permiso = "contratos.view_contrato"
    template_name = "contratos/listado.html"

    def get_context_data(self, **kwargs):
        filtro, propiedad = self.filtro_inmueble()
        contratos = Contrato.objects.filter(propiedad__in=self.inmuebles())
        if propiedad:
            contratos = contratos.filter(propiedad=propiedad)
        hoy = timezone.localdate()
        contratos = list(contratos.select_related("propiedad").prefetch_related("versiones").order_by("-inicio", "-pk"))
        vigentes = {
            contrato.pk for contrato in contratos if contrato.inicio <= hoy and (contrato.fin is None or contrato.fin >= hoy)
        }
        versiones_vigentes = set()
        for contrato in contratos:
            if contrato.pk in vigentes:
                version = next((v for v in contrato.versiones.all()
                                if (v.vigente_desde or contrato.inicio) <= hoy
                                and (v.vigente_hasta is None or hoy <= v.vigente_hasta)), None)
                if version:
                    versiones_vigentes.add(version.pk)
        return super().get_context_data(
            seccion="contratos", filtro=filtro, propiedad=propiedad,
            contratos=contratos, vigentes=vigentes, versiones_vigentes=versiones_vigentes,
            **kwargs,
        )


class RegistrarContratoView(OperacionPortafolioView):
    permiso = "contratos.add_contrato"
    alta_propietario = True
    form_class = ContratoForm
    seccion = "contratos"
    titulo = "Nuevo contrato"
    extra_context = {"revisar_contrato": True}
    campos_propiedad = {"propiedad": "pk"}

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(), "inmuebles": self.inmuebles()}

    def get_initial(self):
        _, propiedad = self.filtro_inmueble()
        return {"propiedad": propiedad} if propiedad else {}

    def guardar(self, datos):
        contrato = registrar_contrato(**datos)
        if contrato.amoblado:
            return url_inventario_amoblado(contrato)
        return reverse("contratos:listado")


class VersionContratoView(OperacionPortafolioView):
    permiso = "contratos.change_contrato"
    form_class = DocumentoForm
    seccion = "contratos"
    titulo = "Nueva versión del contrato"
    extra_context = {"revisar_contrato": True}

    def get_form_kwargs(self):
        self.contrato = get_object_or_404(Contrato, pk=self.kwargs["pk"], propiedad__in=self.inmuebles())
        return super().get_form_kwargs()

    def propiedades_de_operacion(self, datos):
        return (self.contrato.propiedad_id,)

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        ultima = self.contrato.versiones.first()
        contexto["inicio_ultima_vigencia"] = (ultima.vigente_desde if ultima else None) or self.contrato.inicio
        return contexto

    def guardar(self, datos):
        agregar_version(self.contrato, **datos)
        return reverse("contratos:listado")


class InspeccionView(OperacionPortafolioView):
    permiso = "contratos.change_contrato"
    form_class = InspeccionForm
    seccion = "contratos"
    titulo = "Inspección y devolución de anticresis"

    def get_form_kwargs(self):
        self.contrato = get_object_or_404(
            Contrato, pk=self.kwargs["pk"], modalidad="anticresis", propiedad__in=self.inmuebles()
        )
        return super().get_form_kwargs() | {"instance": self.contrato}

    def propiedades_de_operacion(self, datos):
        return (self.contrato.propiedad_id,)

    def guardar(self, datos):
        Contrato.objects.filter(pk=self.contrato.pk).update(**datos)
        return reverse("contratos:listado")


class DescargarContratoView(PortafolioMixin, TemplateView):
    permiso = "contratos.view_contrato"

    def get(self, request, pk):
        version = get_object_or_404(VersionContrato, pk=pk, contrato__propiedad__in=self.inmuebles())
        return FileResponse(version.documento.open("rb"), as_attachment=True,
                            filename=f"contrato-{version.contrato_id}-v{version.numero}.pdf",
                            content_type="application/pdf")
