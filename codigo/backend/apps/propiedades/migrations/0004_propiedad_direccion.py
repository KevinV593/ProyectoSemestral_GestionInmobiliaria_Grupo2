from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("propiedades", "0003_historialestado")]
    operations = [
        migrations.AddField(
            model_name="propiedad", name="direccion",
            field=models.CharField("dirección", blank=True, max_length=255),
        ),
    ]
