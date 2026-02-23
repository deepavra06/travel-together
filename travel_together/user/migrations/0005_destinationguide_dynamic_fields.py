from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('user', '0004_destinationsuggestion'),
    ]

    operations = [
        migrations.AddField(
            model_name='destinationguide',
            name='data_source',
            field=models.CharField(blank=True, max_length=120),
        ),
        migrations.AddField(
            model_name='destinationguide',
            name='image_gallery',
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.AddField(
            model_name='destinationguide',
            name='is_dynamic',
            field=models.BooleanField(default=False),
        ),
    ]
