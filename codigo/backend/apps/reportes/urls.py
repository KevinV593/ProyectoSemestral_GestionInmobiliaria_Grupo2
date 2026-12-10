from django.urls import path
from . import views

app_name = "reportes"
urlpatterns = [
    path("", views.ReportesView.as_view(), name="mensual"),
    path("consolidado/", views.ReporteConsolidadoView.as_view(), name="consolidado"),
    path("cerrar/", views.CerrarPeriodoView.as_view(), name="cerrar"),
    path("exportar/<str:formato>/", views.ExportarReporteView.as_view(), name="exportar"),
]
