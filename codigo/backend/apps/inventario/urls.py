from django.urls import path
from . import views

app_name = "inventario"
urlpatterns = [
    path("", views.InventarioView.as_view(), name="listado"),
    path("nuevo/", views.NuevoInventarioView.as_view(), name="nuevo"),
    path("zonas/nueva/", views.NuevaZonaView.as_view(), name="zona"),
    path("bienes/nuevo/", views.NuevoBienView.as_view(), name="bien"),
    path("bienes/<int:pk>/editar/", views.EditarBienView.as_view(), name="editar_bien"),
    path("bienes/<int:pk>/eliminar/", views.EliminarBienView.as_view(), name="eliminar_bien"),
    path("incidencias/nueva/", views.NuevaIncidenciaView.as_view(), name="incidencia"),
    path("facturas/<int:pk>/", views.DescargarFacturaView.as_view(), name="factura"),
]
