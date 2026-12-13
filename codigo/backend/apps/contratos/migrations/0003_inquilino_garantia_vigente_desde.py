import django.db.models.deletion
from django.db import migrations, models


def completar_inicio_original(apps, schema_editor):
    Contrato = apps.get_model("contratos", "Contrato")
    Version = apps.get_model("contratos", "VersionContrato")
    alias = schema_editor.connection.alias
    inicio = Contrato.objects.using(alias).filter(pk=models.OuterRef("contrato_id")).values("inicio")[:1]
    Version.objects.using(alias).filter(numero=1).update(vigente_desde=models.Subquery(inicio))


class Migration(migrations.Migration):
    dependencies = [("contratos", "0002_versioncontrato_vigente_hasta")]

    operations = [
        migrations.CreateModel(
            name="Inquilino",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("cedula", models.CharField("cédula", max_length=10, unique=True)),
                ("nombre", models.CharField("nombres", max_length=75)),
                ("apellido", models.CharField("apellidos", max_length=75)),
            ],
            options={"ordering": ("apellido", "nombre", "pk")},
        ),
        migrations.AddField(
            model_name="contrato", name="inquilino",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                                    to="contratos.inquilino"),
        ),
        migrations.AddField(
            model_name="contrato", name="garantia",
            field=models.DecimalField("garantía (USD)", blank=True, decimal_places=2,
                                      max_digits=14, null=True),
        ),
        migrations.AddField(
            model_name="versioncontrato", name="vigente_desde", field=models.DateField(blank=True, null=True),
        ),
        migrations.RunPython(completar_inicio_original, migrations.RunPython.noop),
    ]
