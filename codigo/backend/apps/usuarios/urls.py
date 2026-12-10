from django.contrib.auth.views import LogoutView
from django.urls import path

from .views import AccesoView

app_name = "usuarios"
urlpatterns = [
    path("acceso/", AccesoView.as_view(), name="acceso"),
    path("salir/", LogoutView.as_view(), name="salir"),
]
