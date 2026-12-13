from decimal import Decimal, ROUND_HALF_UP

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone

from apps.propiedades.documentos import guardar_con_pdf
from apps.propiedades.models import Propiedad
from .models import ConfiguracionComision, InformeExterno, Liquidacion, Movimiento, Periodo, ReservaExterna


def periodo_abierto(propiedad, fecha):
    # Todas las escrituras del período toman primero el mismo bloqueo.
    Propiedad.objects.select_for_update().get(pk=propiedad.pk)
    periodo, _ = Periodo.objects.select_for_update().get_or_create(
        propiedad=propiedad, mes=fecha.replace(day=1)
    )
    if periodo.cerrado_en:
        raise ValidationError("El período está cerrado.")
    return periodo


def resumen(periodo):
    cero = Decimal("0.00")
    if periodo is None:
        ingresos = egresos = comision = cero
    elif periodo.cerrado_en:
        ingresos, egresos, comision = periodo.ingresos, periodo.egresos, periodo.comision
    else:
        totales = dict(periodo.movimientos.values("tipo").annotate(total=Sum("monto")).values_list("tipo", "total"))
        ingresos = totales.get(Movimiento.Tipo.INGRESO, cero)
        egresos = totales.get(Movimiento.Tipo.EGRESO, cero)
        comision = Liquidacion.objects.filter(periodo=periodo).values_list("monto", flat=True).first() or cero
    return {
        "ingresos": ingresos, "egresos": egresos,
        "comision": comision, "utilidad": ingresos - egresos - comision,
    }


@transaction.atomic
def registrar_movimiento(propiedad, **datos):
    periodo = periodo_abierto(propiedad, datos["fecha"])
    return guardar_con_pdf(Movimiento(periodo=periodo, **datos), "comprobante")


@transaction.atomic
def editar_movimiento(movimiento, datos, comprobante):
    propiedad = movimiento.periodo.propiedad
    periodo = periodo_abierto(propiedad, movimiento.periodo.mes)
    actual = get_object_or_404(periodo.movimientos.select_for_update(), pk=movimiento.pk)
    destino = periodo_abierto(propiedad, datos["fecha"])
    for campo in ("fecha", "tipo", "concepto", "monto"):
        setattr(actual, campo, datos[campo])
    actual.periodo = destino
    if comprobante:
        actual.comprobante = comprobante
    actual.save()
    return destino


@transaction.atomic
def eliminar_movimiento(movimiento):
    periodo = periodo_abierto(movimiento.periodo.propiedad, movimiento.periodo.mes)
    get_object_or_404(periodo.movimientos.select_for_update(), pk=movimiento.pk).delete()
    return periodo


@transaction.atomic
def registrar_informe(propiedad, mes, administrador, reservas=(), **datos):
    periodo = periodo_abierto(propiedad, mes)
    if InformeExterno.objects.filter(periodo=periodo, administrador__iexact=administrador).exists():
        raise ValidationError("Este administrador externo ya tiene un informe en el período.")
    informe = InformeExterno(periodo=periodo, administrador=administrador, **datos)
    guardar_con_pdf(informe, "respaldo")
    try:
        ReservaExterna.objects.bulk_create(ReservaExterna(informe=informe, **fila) for fila in reservas)
    except Exception:
        if informe.respaldo:
            informe.respaldo.storage.delete(informe.respaldo.name)
        raise
    return informe


@transaction.atomic
def registrar_reserva(informe, **datos):
    periodo_abierto(informe.periodo.propiedad, informe.periodo.mes)
    return ReservaExterna.objects.create(informe=informe, **datos)


@transaction.atomic
def configurar_comision(propiedad, porcentaje, usuario):
    Propiedad.objects.select_for_update().get(pk=propiedad.pk)
    if not ConfiguracionComision.objects.filter(propiedad=propiedad).exists() and not usuario.has_perm("finanzas.add_configuracioncomision"):
        raise PermissionDenied
    ConfiguracionComision.objects.update_or_create(propiedad=propiedad, defaults={"porcentaje": porcentaje})


def ingreso_bruto_facturado(periodo):
    if periodo is None:
        return Decimal("0.00")
    if periodo.cerrado_en:
        return periodo.ingresos
    return periodo.movimientos.filter(tipo=Movimiento.Tipo.INGRESO).aggregate(total=Sum("monto", default=0))["total"]


@transaction.atomic
def calcular_comision(propiedad, mes, usuario):
    periodo = periodo_abierto(propiedad, mes)
    tasa = ConfiguracionComision.objects.filter(propiedad=propiedad).values_list("porcentaje", flat=True).first()
    if tasa is None:
        raise ValidationError("Configura el porcentaje antes de calcular la comisión.")
    if Liquidacion.objects.filter(periodo=periodo).exists() and not usuario.has_perm("finanzas.change_liquidacion"):
        raise PermissionDenied
    base = ingreso_bruto_facturado(periodo)
    monto = (base * tasa / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    Liquidacion.objects.update_or_create(
        periodo=periodo, defaults={"base": base, "porcentaje": tasa, "monto": monto}
    )
    return periodo


@transaction.atomic
def cerrar_periodo(propiedad, mes, usuario):
    periodo = periodo_abierto(propiedad, mes)
    tasa = ConfiguracionComision.objects.filter(propiedad=propiedad).values_list("porcentaje", flat=True).first()
    if tasa is not None and not Liquidacion.objects.filter(
        periodo=periodo, base=ingreso_bruto_facturado(periodo), porcentaje=tasa,
    ).exists():
        raise ValidationError("Calcula o actualiza la comisión aplicable antes de cerrar el período.")
    totales = resumen(periodo)
    periodo.ingresos = totales["ingresos"]
    periodo.egresos = totales["egresos"]
    periodo.comision = totales["comision"]
    periodo.cerrado_en = timezone.now()
    periodo.cerrado_por = usuario
    periodo.save(update_fields=("ingresos", "egresos", "comision", "cerrado_en", "cerrado_por"))
    return periodo
