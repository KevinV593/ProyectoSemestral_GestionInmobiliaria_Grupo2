from urllib.parse import urlencode

from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.views.generic import TemplateView

from apps.propiedades.portal import ConsultaFinancieraMixin, OperacionPortafolioView, OperacionView
from .forms import (
    CalcularComisionForm, ConfiguracionComisionForm, InformeExternoForm,
    MovimientoForm, ReservaExternaForm, SeleccionPeriodoForm,
)
from .models import ConfiguracionComision, InformeExterno, Liquidacion, Movimiento, Periodo
from .services import (
    calcular_comision, configurar_comision, registrar_informe, registrar_movimiento,
    registrar_reserva, resumen,
)


def url_periodo(nombre, periodo):
    parametros = urlencode({"propiedad": periodo.propiedad_id, "mes": periodo.mes.strftime("%Y-%m")})
    return f"{reverse(nombre)}?{parametros}"


class MovimientosView(ConsultaFinancieraMixin, TemplateView):
    permiso = "finanzas.view_movimiento"
    template_name = "finanzas/movimientos.html"

    def get_context_data(self, **kwargs):
        filtro = self.limitar_formulario(SeleccionPeriodoForm(self.request.GET or None), {"propiedad": "pk"})
        mostrar_informes = (
            self.request.user.rol in {"propietario", "contador"}
            or self.request.user.has_perm("finanzas.view_informeexterno")
        )
        contexto = {"seccion": "movimientos", "filtro": filtro, "mostrar_informes": mostrar_informes}
        if filtro.is_valid():
            periodo = Periodo.objects.filter(**filtro.cleaned_data).first()
            totales = resumen(periodo)
            contexto.update(
                seleccionado=True, periodo=periodo, totales=totales,
                propiedad=filtro.cleaned_data["propiedad"], mes=filtro.cleaned_data["mes"],
                balance=totales["ingresos"] - totales["egresos"],
                movimientos=periodo.movimientos.order_by("-fecha", "-pk") if periodo else (),
                informes=InformeExterno.objects.filter(periodo=periodo).prefetch_related("reservas")
                if periodo and mostrar_informes else (),
            )
        return super().get_context_data(**contexto, **kwargs)


class NuevoMovimientoView(OperacionPortafolioView):
    permiso = "finanzas.add_movimiento"
    form_class = MovimientoForm
    seccion = "movimientos"
    titulo = "Registrar movimiento"
    campos_propiedad = {"propiedad": "pk"}

    def guardar(self, datos):
        movimiento = registrar_movimiento(**datos)
        return url_periodo("finanzas:movimientos", movimiento.periodo)


class DescargarComprobanteView(ConsultaFinancieraMixin, TemplateView):
    permiso = "finanzas.view_movimiento"

    def get(self, request, pk):
        movimiento = get_object_or_404(
            Movimiento, pk=pk, comprobante__gt="", periodo__propiedad__in=self.inmuebles()
        )
        return FileResponse(movimiento.comprobante.open("rb"), as_attachment=True,
                            filename=f"comprobante-{pk}.pdf", content_type="application/pdf")


class InformeExternoView(OperacionPortafolioView):
    permiso = "finanzas.add_informeexterno"
    form_class = InformeExternoForm
    seccion = "movimientos"
    titulo = "Registrar informe externo"
    campos_propiedad = {"propiedad": "pk"}

    def guardar(self, datos):
        informe = registrar_informe(**datos)
        return url_periodo("finanzas:movimientos", informe.periodo)


class ReservaExternaView(OperacionPortafolioView):
    permiso = "finanzas.add_reservaexterna"
    form_class = ReservaExternaForm
    seccion = "movimientos"
    titulo = "Registrar reserva del informe"
    campos_propiedad = {"informe": "periodo__propiedad"}

    def guardar(self, datos):
        reserva = registrar_reserva(**datos)
        return url_periodo("finanzas:movimientos", reserva.informe.periodo)


class DescargarInformeView(ConsultaFinancieraMixin, TemplateView):
    permiso = "finanzas.view_informeexterno"

    def get(self, request, pk):
        informe = get_object_or_404(
            InformeExterno, pk=pk, respaldo__gt="", periodo__propiedad__in=self.inmuebles()
        )
        return FileResponse(informe.respaldo.open("rb"), as_attachment=True,
                            filename=f"informe-{pk}.pdf", content_type="application/pdf")


class ComisionesView(ConsultaFinancieraMixin, TemplateView):
    permiso = "finanzas.view_liquidacion"
    template_name = "finanzas/comisiones.html"

    def get_context_data(self, **kwargs):
        filtro = self.limitar_formulario(SeleccionPeriodoForm(self.request.GET or None), {"propiedad": "pk"})
        configuraciones = ConfiguracionComision.objects.filter(propiedad__in=self.inmuebles()).select_related("propiedad")
        liquidaciones = Liquidacion.objects.filter(periodo__propiedad__in=self.inmuebles()).select_related("periodo__propiedad")
        seleccion = {}
        if filtro.is_valid():
            propiedad, mes = filtro.cleaned_data["propiedad"], filtro.cleaned_data["mes"]
            seleccion = {
                "propiedad": propiedad, "mes": mes,
                "configuracion": configuraciones.filter(propiedad=propiedad).first(),
                "liquidacion": liquidaciones.filter(periodo__propiedad=propiedad, periodo__mes=mes).first(),
                "periodo": Periodo.objects.filter(propiedad=propiedad, mes=mes).first(),
            }
        return super().get_context_data(
            seccion="comisiones", filtro=filtro,
            configuraciones=configuraciones.order_by("propiedad__nombre"),
            liquidaciones=liquidaciones.order_by("-periodo__mes", "periodo__propiedad__nombre"),
            **seleccion, **kwargs,
        )


class ConfigurarComisionView(OperacionView):
    permiso = "finanzas.change_configuracioncomision"
    form_class = ConfiguracionComisionForm
    seccion = "comisiones"
    titulo = "Configurar comisión"

    def guardar(self, datos):
        configurar_comision(usuario=self.request.user, **datos)
        return reverse("finanzas:comisiones")


class CalcularComisionView(OperacionView):
    permiso = "finanzas.add_liquidacion"
    form_class = CalcularComisionForm
    seccion = "comisiones"
    titulo = "Calcular comisión"

    def guardar(self, datos):
        calcular_comision(datos["propiedad"], datos["mes"], datos["base"], self.request.user)
        return reverse("finanzas:comisiones")
