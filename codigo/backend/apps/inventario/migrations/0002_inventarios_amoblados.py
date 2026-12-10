from django.db import migrations


def crear_inventarios_faltantes(apps, schema_editor):
    alias = schema_editor.connection.alias
    Contrato = apps.get_model("contratos", "Contrato")
    Inventario = apps.get_model("inventario", "Inventario")
    contratos = Contrato.objects.using(alias).filter(amoblado=True, inventario__isnull=True)
    for contrato_id, propiedad_id in contratos.values_list("pk", "propiedad_id").iterator():
        Inventario.objects.using(alias).get_or_create(
            contrato_id=contrato_id, defaults={"propiedad_id": propiedad_id}
        )


class Migration(migrations.Migration):
    dependencies = [
        ("contratos", "0002_versioncontrato_vigente_hasta"),
        ("inventario", "0001_initial"),
    ]

    operations = [migrations.RunPython(crear_inventarios_faltantes, migrations.RunPython.noop)]
