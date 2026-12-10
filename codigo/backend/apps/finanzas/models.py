from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from apps.propiedades.documentos import ruta_pdf, validar_pdf


class Periodo(models.Model):
    propiedad = models.ForeignKey("propiedades.Propiedad", on_delete=models.PROTECT)
    mes = models.DateField()
    cerrado_en = models.DateTimeField(null=True, blank=True)
    cerrado_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT)
    ingresos = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    egresos = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    comision = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    def __str__(self):
        return f"{self.propiedad} · {self.mes:%m/%Y}"

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("propiedad", "mes"), name="periodo_unico_por_propiedad"),
            models.CheckConstraint(condition=models.Q(mes__day=1), name="periodo_inicio_de_mes"),
        ]


class Movimiento(models.Model):
    class Tipo(models.TextChoices):
        INGRESO = "ingreso", "Ingreso"
        EGRESO = "egreso", "Egreso"

    periodo = models.ForeignKey(Periodo, related_name="movimientos", on_delete=models.PROTECT)
    tipo = models.CharField(max_length=7, choices=Tipo.choices)
    concepto = models.CharField(max_length=120)
    fecha = models.DateField()
    monto = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    comprobante = models.FileField(upload_to=ruta_pdf, validators=[validar_pdf], blank=True)


class ConfiguracionComision(models.Model):
    propiedad = models.OneToOneField("propiedades.Propiedad", on_delete=models.PROTECT)
    porcentaje = models.DecimalField(
        max_digits=5, decimal_places=2, choices=[(Decimal(n), f"{n} %") for n in ("20", "25", "30")]
    )


class Liquidacion(models.Model):
    periodo = models.OneToOneField(Periodo, related_name="liquidacion", on_delete=models.PROTECT)
    base = models.DecimalField(max_digits=14, decimal_places=2)
    porcentaje = models.DecimalField(max_digits=5, decimal_places=2)
    monto = models.DecimalField(max_digits=14, decimal_places=2)


class InformeExterno(models.Model):
    periodo = models.ForeignKey(Periodo, on_delete=models.PROTECT)
    administrador = models.CharField("administrador externo", max_length=150)
    monto_total = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    respaldo = models.FileField(upload_to=ruta_pdf, validators=[validar_pdf], blank=True)

    def __str__(self):
        return f"{self.periodo} · {self.administrador}"

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("periodo", "administrador"), name="informe_externo_por_periodo"),
        ]


class ReservaExterna(models.Model):
    informe = models.ForeignKey(InformeExterno, related_name="reservas", on_delete=models.PROTECT)
    plataforma = models.CharField(max_length=100)
    entrada = models.DateField()
    salida = models.DateField()
    monto = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(salida__gte=models.F("entrada")), name="fechas_reserva_validas"),
        ]
