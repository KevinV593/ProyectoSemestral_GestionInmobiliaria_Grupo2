from datetime import timedelta
from hashlib import sha256
from urllib.parse import urlencode

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.urls import reverse

from apps.inventario.models import Inventario
from apps.propiedades.documentos import guardar_con_pdf
from apps.propiedades.models import Propiedad
from .models import Contrato, Inquilino, VersionContrato


def contratos_superpuestos(propiedad, inicio, fin, excluir=None):
    contratos = Contrato.objects.filter(propiedad=propiedad).filter(Q(fin__isnull=True) | Q(fin__gte=inicio))
    if fin:
        contratos = contratos.filter(inicio__lte=fin)
    if excluir:
        contratos = contratos.exclude(pk=excluir)
    return contratos.exists()


@transaction.atomic
def agregar_version(contrato, documento, nueva_fecha_fin=None, nueva_fecha_inicio=None):
    Propiedad.objects.select_for_update().get(pk=contrato.propiedad_id)
    contrato = Contrato.objects.select_for_update().get(pk=contrato.pk)
    anterior = contrato.versiones.first()
    inicio_anterior = (anterior.vigente_desde if anterior else None) or contrato.inicio
    inicio_version = nueva_fecha_inicio or inicio_anterior
    fin_version = nueva_fecha_fin if nueva_fecha_inicio else nueva_fecha_fin or contrato.fin
    if nueva_fecha_inicio:
        if nueva_fecha_inicio <= inicio_anterior:
            raise ValidationError("La renovación debe comenzar después del inicio de la última vigencia.")
        if contrato.fin and nueva_fecha_inicio - timedelta(days=1) != contrato.fin:
            raise ValidationError("La renovación debe comenzar al día siguiente del fin de la última vigencia.")
    if nueva_fecha_inicio or nueva_fecha_fin:
        if fin_version and fin_version < inicio_version:
            raise ValidationError("La fecha de fin no puede ser anterior al inicio del contrato.")
        if contratos_superpuestos(contrato.propiedad_id, contrato.inicio, fin_version, excluir=contrato.pk):
            raise ValidationError("La nueva vigencia se superpone con otro contrato.")
        if nueva_fecha_inicio and anterior and anterior.vigente_hasta is None:
            anterior.vigente_hasta = nueva_fecha_inicio - timedelta(days=1)
            anterior.save(update_fields=("vigente_hasta",))
        contrato.fin = fin_version
        contrato.save(update_fields=("fin",))
    huella = sha256()
    for bloque in documento.chunks():
        huella.update(bloque)
    documento.seek(0)
    version = VersionContrato(
        contrato=contrato, numero=anterior.numero + 1 if anterior else 1,
        documento=documento, sha256=huella.hexdigest(), vigente_desde=inicio_version, vigente_hasta=fin_version,
    )
    return guardar_con_pdf(version, "documento")


@transaction.atomic
def registrar_contrato(
    documento, propiedad, inicio, fin, cedula_inquilino="", nombres_inquilino="", apellidos_inquilino="", **datos
):
    propiedad = Propiedad.objects.select_for_update().get(pk=propiedad.pk)
    if propiedad.estado in dict(Contrato._meta.get_field("modalidad").choices) and datos["modalidad"] != propiedad.estado:
        raise ValidationError("La modalidad del contrato debe coincidir con la de la propiedad.")
    if contratos_superpuestos(propiedad, inicio, fin):
        raise ValidationError("Ya existe un contrato que se superpone con estas fechas.")
    if cedula_inquilino:
        inquilino, _ = Inquilino.objects.get_or_create(
            cedula=cedula_inquilino,
            defaults={"nombre": nombres_inquilino, "apellido": apellidos_inquilino},
        )
        if (inquilino.nombre.casefold(), inquilino.apellido.casefold()) != (
            nombres_inquilino.casefold(), apellidos_inquilino.casefold(),
        ):
            raise ValidationError("Verifica que la cédula y los nombres correspondan al mismo inquilino.")
        datos["inquilino"] = inquilino
    contrato = Contrato.objects.create(propiedad=propiedad, inicio=inicio, fin=fin, **datos)
    if contrato.amoblado:
        Inventario.objects.create(propiedad=propiedad, contrato=contrato)
    agregar_version(contrato, documento)
    return contrato


def url_inventario_amoblado(contrato):
    parametros = urlencode({"propiedad": contrato.propiedad_id, "inventario": contrato.inventario.pk})
    return f"{reverse('inventario:listado')}?{parametros}"
