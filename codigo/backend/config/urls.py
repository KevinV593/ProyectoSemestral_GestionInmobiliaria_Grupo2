from django.contrib import admin
from django.urls import include, path
from apps.usuarios.views import InicioView

urlpatterns = [
    path("", InicioView.as_view(), name="inicio"),
    path("", include("apps.usuarios.urls")),
    path("propiedades/", include("apps.propiedades.urls")),
    path("contratos/", include("apps.contratos.urls")),
    path("inventario/", include("apps.inventario.urls")),
    path("finanzas/", include("apps.finanzas.urls")),
    path("reportes/", include("apps.reportes.urls")),
    path("admin/", admin.site.urls),
]
