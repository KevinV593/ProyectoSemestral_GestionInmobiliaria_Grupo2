from django.urls import path
from . import views

app_name = "finanzas"
urlpatterns = [
    path("movimientos/", views.MovimientosView.as_view(), name="movimientos"),
    path("movimientos/nuevo/", views.NuevoMovimientoView.as_view(), name="nuevo"),
    path("movimientos/<int:pk>/editar/", views.EditarMovimientoView.as_view(), name="editar"),
    path("movimientos/<int:pk>/eliminar/", views.EliminarMovimientoView.as_view(), name="eliminar"),
    path("movimientos/comprobantes/<int:pk>/", views.DescargarComprobanteView.as_view(), name="comprobante"),
    path("informes/nuevo/", views.InformeExternoView.as_view(), name="informe"),
    path("informes/reservas/nueva/", views.ReservaExternaView.as_view(), name="reserva"),
    path("informes/<int:pk>/respaldo/", views.DescargarInformeView.as_view(), name="respaldo"),
    path("comisiones/", views.ComisionesView.as_view(), name="comisiones"),
    path("comisiones/configurar/", views.ConfigurarComisionView.as_view(), name="configurar"),
    path("comisiones/calcular/", views.CalcularComisionView.as_view(), name="calcular"),
]
