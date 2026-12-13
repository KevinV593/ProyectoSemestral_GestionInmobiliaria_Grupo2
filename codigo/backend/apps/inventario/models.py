from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models

from apps.propiedades.documentos import ruta_pdf, validar_pdf


class Inventario(models.Model):
    propiedad = models.ForeignKey("propiedades.Propiedad", on_delete=models.PROTECT)
    contrato = models.OneToOneField("contratos.Contrato", on_delete=models.PROTECT, null=True, blank=True)

    def __str__(self):
        return f"{self.propiedad} · {self.contrato.get_modalidad_display() if self.contrato else 'Inventario general'}"


class Zona(models.Model):
    inventario = models.ForeignKey(Inventario, related_name="zonas", on_delete=models.PROTECT)
    nombre = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.inventario.propiedad} · {self.nombre}"


class Bien(models.Model):
    zona = models.ForeignKey(Zona, related_name="bienes", on_delete=models.PROTECT)
    nombre = models.CharField(max_length=120)
    precio = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    cantidad = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    estado = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.zona} · {self.nombre}"

    @property
    def valor(self):
        return self.precio * self.cantidad


class Incidencia(models.Model):
    propiedad = models.ForeignKey("propiedades.Propiedad", on_delete=models.PROTECT)
    bien = models.ForeignKey(Bien, on_delete=models.PROTECT, blank=True, null=True)
    fecha = models.DateField(null=True, blank=True)
    descripcion = models.TextField("descripción")
    responsable = models.CharField(max_length=120, blank=True)
    monto = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(Decimal("0"))], null=True, blank=True)
    factura = models.FileField(upload_to=ruta_pdf, validators=[validar_pdf], blank=True)
