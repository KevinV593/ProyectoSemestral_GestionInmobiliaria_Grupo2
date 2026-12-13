from django.conf import settings
from django.db import models
from django.db.models import F, Q


class Propiedad(models.Model):
    class Tipo(models.TextChoices):
        CASA = "Casa", "Casa"
        DEPARTAMENTO = "Departamento", "Departamento"
        LOCAL_COMERCIAL = "Local comercial", "Local comercial"

    class Estado(models.TextChoices):
        RENTA_FIJA = "renta_fija", "Renta fija"
        RENTA_TEMPORAL = "renta_temporal", "Renta temporal"
        ANTICRESIS = "anticresis", "Anticresis"
        LIBRE = "libre", "Libre"
        EN_REPARACION = "en_reparacion", "En reparación"

    nombre = models.CharField(max_length=150)
    direccion = models.CharField("dirección", max_length=255, blank=True)
    tipo_propiedad = models.CharField(max_length=50)
    superficie_m2 = models.DecimalField(max_digits=12, decimal_places=2)
    anio_adquisicion = models.PositiveSmallIntegerField("año de adquisición")
    valor_adquisicion = models.DecimalField("valor de adquisición", max_digits=14, decimal_places=2)
    infraestructura = models.TextField()
    estado = models.CharField(max_length=15, choices=Estado.choices)

    class Meta:
        ordering = ("nombre", "pk")
        verbose_name_plural = "propiedades"

    def __str__(self):
        return self.nombre


class Titularidad(models.Model):
    propietario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        limit_choices_to={"rol": "propietario"},
    )
    propiedad = models.ForeignKey(
        Propiedad, on_delete=models.PROTECT, related_name="titularidades"
    )
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField(null=True, blank=True)

    def __str__(self):
        return f"{self.propiedad} · {self.propietario}"

    class Meta:
        verbose_name_plural = "titularidades"
        constraints = [
            models.CheckConstraint(
                condition=Q(fecha_fin__isnull=True) | Q(fecha_fin__gte=F("fecha_inicio")),
                name="titularidad_fechas_validas",
            ),
            models.UniqueConstraint(
                fields=("propietario", "propiedad"),
                condition=Q(fecha_fin__isnull=True),
                name="titularidad_abierta_unica",
            ),
        ]


class HistorialEstado(models.Model):
    propiedad = models.ForeignKey(Propiedad, related_name="historial_estado", on_delete=models.PROTECT)
    anterior = models.CharField(max_length=15, choices=Propiedad.Estado.choices)
    nuevo = models.CharField(max_length=15, choices=Propiedad.Estado.choices)
    fecha = models.DateTimeField(auto_now_add=True)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)

    class Meta:
        ordering = ("-fecha", "-pk")
