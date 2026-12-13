from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("inventario", "0002_inventarios_amoblados")]
    operations = [
        migrations.AddField(
            model_name="incidencia", name="fecha", field=models.DateField(blank=True, null=True),
        ),
    ]
