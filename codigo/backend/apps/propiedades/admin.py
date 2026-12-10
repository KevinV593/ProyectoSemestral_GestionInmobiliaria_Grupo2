from django.contrib import admin

from .forms import NuevaPropiedadForm
from .models import Propiedad, Titularidad

@admin.register(Propiedad)
class PropiedadAdmin(admin.ModelAdmin):
    form = NuevaPropiedadForm


@admin.register(Titularidad)
class TitularidadAdmin(admin.ModelAdmin):
    list_display = ("propiedad", "propietario", "fecha_inicio", "fecha_fin")

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
