from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from apps.usuarios.models import Usuario
from .models import HistorialEstado, Propiedad, Titularidad


def propiedades_visibles(usuario):
    """RF-02 / RNF-01: autorizar cada consulta por rol y titularidad."""
    if usuario.rol == Usuario.Rol.ADMINISTRADOR:
        return Propiedad.objects.all()
    if usuario.rol != Usuario.Rol.PROPIETARIO:
        raise PermissionDenied

    return Propiedad.objects.filter(
        titularidades__propietario=usuario,
        titularidades__fecha_inicio__lte=timezone.localdate(),
        titularidades__fecha_fin__isnull=True,
    )


@transaction.atomic
def cambiar_estado(propiedad, estado, usuario):
    actual = Propiedad.objects.select_for_update().get(pk=propiedad.pk)
    if actual.estado == estado:
        return
    HistorialEstado.objects.create(propiedad=actual, anterior=actual.estado, nuevo=estado, usuario=usuario)
    actual.estado = estado
    actual.save(update_fields=("estado",))


@transaction.atomic
def registrar_titularidad(propiedad, propietario, fecha_inicio, reemplazar=None):
    Propiedad.objects.select_for_update().get(pk=propiedad.pk)
    vigentes = Titularidad.objects.filter(propiedad=propiedad, fecha_fin__isnull=True)
    if reemplazar and not vigentes.filter(pk=reemplazar.pk).exists():
        raise ValidationError("La titularidad que seleccionaste ya no está vigente.")
    if vigentes.filter(propietario=propietario).exists():
        raise ValidationError("Este usuario ya figura como titular vigente.")
    if reemplazar:
        vigentes.filter(pk=reemplazar.pk).update(fecha_fin=fecha_inicio)
    return Titularidad.objects.create(
        propiedad=propiedad, propietario=propietario, fecha_inicio=fecha_inicio
    )
