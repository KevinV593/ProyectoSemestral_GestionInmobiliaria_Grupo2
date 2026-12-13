from hashlib import sha256
from urllib.parse import urlencode

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.urls import reverse

from apps.inventario.models import Inventario
from apps.propiedades.documentos import guardar_con_pdf
from apps.propiedades.models import Propiedad
from .models import Contrato, VersionContrato


def contratos_superpuestos(propiedad, inicio, fin, excluir=None):
    contratos = Contrato.objects.filter(propiedad=propiedad).filter(Q(fin__isnull=True) | Q(fin__gte=inicio))
    if fin:
        contratos = contratos.filter(inicio__lte=fin)
    if excluir:
        contratos = contratos.exclude(pk=excluir)
    return contratos.exists()


@transaction.atomic
def agregar_version(contrato, documento, nueva_fecha_fin=None):
    Propiedad.objects.select_for_update().get(pk=contrato.propiedad_id)
    contrato = Contrato.objects.select_for_update().get(pk=contrato.pk)
    if nueva_fecha_fin:
        if nueva_fecha_fin < contrato.inicio:
            raise ValidationError("La fecha de fin no puede ser anterior al inicio del contrato.")
        if contratos_superpuestos(contrato.propiedad_id, contrato.inicio, nueva_fecha_fin, excluir=contrato.pk):
            raise ValidationError("La nueva vigencia se superpone con otro contrato.")
        contrato.fin = nueva_fecha_fin
        contrato.save(update_fields=("fin",))
    anterior = contrato.versiones.first()
    huella = sha256()
    for bloque in documento.chunks():
        huella.update(bloque)
    documento.seek(0)
    version = VersionContrato(
        contrato=contrato, numero=anterior.numero + 1 if anterior else 1,
        documento=documento, sha256=huella.hexdigest(), vigente_hasta=contrato.fin,
    )
    return guardar_con_pdf(version, "documento")


@transaction.atomic
def registrar_contrato(documento, propiedad, inicio, fin, **datos):
    propiedad = Propiedad.objects.select_for_update().get(pk=propiedad.pk)
    if propiedad.estado in dict(Contrato._meta.get_field("modalidad").choices) and datos["modalidad"] != propiedad.estado:
        raise ValidationError("La modalidad del contrato debe coincidir con la de la propiedad.")
    if contratos_superpuestos(propiedad, inicio, fin):
        raise ValidationError("Ya existe un contrato que se superpone con estas fechas.")
    contrato = Contrato.objects.create(propiedad=propiedad, inicio=inicio, fin=fin, **datos)
    if contrato.amoblado:
        Inventario.objects.create(propiedad=propiedad, contrato=contrato)
    agregar_version(contrato, documento)
    return contrato


def url_inventario_amoblado(contrato):
    parametros = urlencode({"propiedad": contrato.propiedad_id, "inventario": contrato.inventario.pk})
    return f"{reverse('inventario:listado')}?{parametros}"
