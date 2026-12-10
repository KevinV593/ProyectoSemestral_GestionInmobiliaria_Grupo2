from django.urls import path
from . import views

app_name = "contratos"
urlpatterns = [
    path("", views.ContratosView.as_view(), name="listado"),
    path("nuevo/", views.RegistrarContratoView.as_view(), name="nuevo"),
    path("<int:pk>/version/", views.VersionContratoView.as_view(), name="version"),
    path("<int:pk>/inspeccion/", views.InspeccionView.as_view(), name="inspeccion"),
    path("archivos/<int:pk>/", views.DescargarContratoView.as_view(), name="descargar"),
]
