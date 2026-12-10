import csv
from io import BytesIO

from django.http import FileResponse, HttpResponse, HttpResponseBadRequest
from django.utils import timezone
from django.views.generic import TemplateView
from openpyxl import Workbook
from reportlab.pdfgen.canvas import Canvas

from apps.finanzas.forms import CerrarPeriodoForm, SeleccionMesForm, SeleccionPeriodoForm
from apps.finanzas.models import Periodo
from apps.finanzas.services import cerrar_periodo, resumen
from apps.finanzas.views import url_periodo
from apps.propiedades.portal import ConsultaFinancieraMixin, OperacionPortafolioView, PortafolioMixin


class ReportesView(ConsultaFinancieraMixin, TemplateView):
    permiso = "finanzas.view_periodo"
    template_name = "reportes/mensual.html"

    def get_context_data(self, **kwargs):
        filtro = self.limitar_formulario(SeleccionPeriodoForm(self.request.GET or None), {"propiedad": "pk"})
        contexto = {"seccion": "reportes", "filtro": filtro}
        if filtro.is_valid():
            periodo = Periodo.objects.filter(**filtro.cleaned_data).first()
            contexto.update(
                seleccionado=True, periodo=periodo, totales=resumen(periodo),
                propiedad=filtro.cleaned_data["propiedad"], mes=filtro.cleaned_data["mes"],
                consulta=self.request.GET.urlencode(),
            )
        return super().get_context_data(**contexto, **kwargs)


class CerrarPeriodoView(OperacionPortafolioView):
    permiso = "finanzas.change_periodo"
    form_class = CerrarPeriodoForm
    seccion = "reportes"
    titulo = "Cerrar período mensual"
    campos_propiedad = {"propiedad": "pk"}

    def get_initial(self):
        filtro = self.limitar_formulario(SeleccionPeriodoForm(self.request.GET), self.campos_propiedad)
        return filtro.cleaned_data if filtro.is_valid() else {}

    def get_context_data(self, **kwargs):
        datos = self.request.POST if self.request.method == "POST" else self.request.GET
        filtro = self.limitar_formulario(SeleccionPeriodoForm(datos), self.campos_propiedad)
        if filtro.is_valid():
            periodo = Periodo.objects.filter(**filtro.cleaned_data).first()
            kwargs.update(
                cierre_resumen=resumen(periodo), cierre_propiedad=filtro.cleaned_data["propiedad"],
                cierre_mes=filtro.cleaned_data["mes"],
            )
        return super().get_context_data(**kwargs)

    def guardar(self, datos):
        periodo = cerrar_periodo(datos["propiedad"], datos["mes"], self.request.user)
        return url_periodo("reportes:mensual", periodo)


class ReporteConsolidadoView(ConsultaFinancieraMixin, TemplateView):
    permiso = "finanzas.view_periodo"
    template_name = "reportes/consolidado.html"

    def get_context_data(self, **kwargs):
        datos = self.request.GET or None
        if datos is None and self.request.user.rol == "contador":
            datos = {"mes": timezone.localdate().strftime("%Y-%m")}
        filtro = SeleccionMesForm(datos)
        contexto = {"seccion": "reportes", "filtro": filtro}
        if filtro.is_valid():
            periodos = Periodo.objects.filter(
                mes=filtro.cleaned_data["mes"], propiedad__in=self.inmuebles()
            ).select_related("propiedad")
            filas = [(periodo.propiedad, resumen(periodo)) for periodo in periodos.order_by("propiedad__nombre")]
            totales = {clave: sum((fila[clave] for _, fila in filas), valor) for clave, valor in resumen(None).items()}
            contexto.update(seleccionado=True, filas=filas, totales=totales, mes=filtro.cleaned_data["mes"])
        return super().get_context_data(**contexto, **kwargs)


class ExportarReporteView(PortafolioMixin, TemplateView):
    permiso = "finanzas.view_periodo"

    def get(self, request, formato):
        filtro = self.limitar_formulario(SeleccionPeriodoForm(request.GET), {"propiedad": "pk"})
        if not filtro.is_valid() or formato not in {"csv", "pdf", "xlsx"}:
            return HttpResponseBadRequest("Selecciona una propiedad, un mes y un formato válido.")
        periodo = Periodo.objects.filter(**filtro.cleaned_data).first()
        totales = resumen(periodo)
        propiedad = filtro.cleaned_data["propiedad"]
        nombre = f"reporte-{propiedad.pk}-{filtro.cleaned_data['mes']:%Y-%m}"
        if formato == "csv":
            respuesta = HttpResponse(content_type="text/csv; charset=utf-8")
            respuesta["Content-Disposition"] = f'attachment; filename="{nombre}.csv"'
            salida = csv.writer(respuesta)
            salida.writerow(totales.keys())
            salida.writerow(totales.values())
            return respuesta

        if formato == "xlsx":
            archivo = BytesIO()
            libro = Workbook()
            hoja = libro.active
            hoja.title = "Reporte mensual"
            hoja.append(list(totales.keys()))
            hoja.append(list(totales.values()))
            for celda in hoja[2]:
                celda.number_format = "#,##0.00"
            libro.save(archivo)
            archivo.seek(0)
            return FileResponse(
                archivo, as_attachment=True, filename=f"{nombre}.xlsx",
                content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )

        archivo = BytesIO()
        pdf = Canvas(archivo)
        pdf.setTitle(nombre)
        pdf.drawString(72, 780, f"Doma · {nombre}")
        pdf.drawString(72, 754, str(propiedad)[:90])
        for indice, (concepto, monto) in enumerate(totales.items()):
            pdf.drawString(72, 720 - 22 * indice, f"{concepto.capitalize()}: {monto:.2f}")
        pdf.save()
        archivo.seek(0)
        return FileResponse(archivo, as_attachment=True, filename=f"{nombre}.pdf", content_type="application/pdf")
