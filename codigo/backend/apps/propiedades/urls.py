from django.urls import path

from .views import (
    DetallePropiedadView,
    EditarPropiedadView,
    EstadoPropiedadView,
    NuevaPropiedadView,
    PropiedadesView,
    TitularidadView,
)

app_name = "propiedades"
urlpatterns = [
    path("", PropiedadesView.as_view(), name="listado"),
    path("nueva/", NuevaPropiedadView.as_view(), name="nueva"),
    path("<int:pk>/", DetallePropiedadView.as_view(), name="detalle"),
    path("<int:pk>/editar/", EditarPropiedadView.as_view(), name="editar"),
    path("<int:pk>/estado/", EstadoPropiedadView.as_view(), name="estado"),
    path("<int:pk>/titularidad/", TitularidadView.as_view(), name="titularidad"),
]
