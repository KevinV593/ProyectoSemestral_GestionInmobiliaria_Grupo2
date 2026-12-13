from django.db import models

from apps.propiedades.documentos import ruta_pdf, validar_pdf


class Inquilino(models.Model):
    cedula = models.CharField("cédula", max_length=10, unique=True)
    nombre = models.CharField("nombres", max_length=75)
    apellido = models.CharField("apellidos", max_length=75)

    class Meta:
        ordering = ("apellido", "nombre", "pk")

    def __str__(self):
        return f"{self.cedula} · {self.nombre} {self.apellido}"


class Contrato(models.Model):
    propiedad = models.ForeignKey("propiedades.Propiedad", on_delete=models.PROTECT)
    modalidad = models.CharField(max_length=15, choices=[
        ("renta_fija", "Renta fija"), ("renta_temporal", "Renta temporal"), ("anticresis", "Anticresis"),
    ])
    contraparte = models.CharField("inquilino o administrador externo", max_length=150)
    inquilino = models.ForeignKey(Inquilino, on_delete=models.PROTECT, null=True, blank=True)
    garantia = models.DecimalField("garantía (USD)", max_digits=14, decimal_places=2, null=True, blank=True)
    inicio = models.DateField()
    fin = models.DateField(blank=True, null=True)
    monto_anticresis = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    plazo_meses = models.PositiveIntegerField(null=True, blank=True)
    amoblado = models.BooleanField(default=False)
    inspeccion = models.TextField(blank=True)
    estado_devolucion = models.CharField(max_length=120, blank=True)

    def __str__(self):
        return f"{self.propiedad} · {self.get_modalidad_display()} · {self.inicio}"


class VersionContrato(models.Model):
    contrato = models.ForeignKey(Contrato, related_name="versiones", on_delete=models.PROTECT)
    numero = models.PositiveIntegerField()
    documento = models.FileField(upload_to=ruta_pdf, validators=[validar_pdf])
    sha256 = models.CharField(max_length=64)
    vigente_desde = models.DateField(null=True, blank=True)
    vigente_hasta = models.DateField(null=True, blank=True)
    fecha_carga = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-numero",)
        constraints = [
            models.UniqueConstraint(fields=("contrato", "numero"), name="version_unica_por_contrato"),
        ]
