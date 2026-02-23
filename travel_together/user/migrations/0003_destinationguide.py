from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('user', '0002_travelprofile_personality_quiz'),
    ]

    operations = [
        migrations.CreateModel(
            name='DestinationGuide',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(db_index=True, max_length=120)),
                ('country', models.CharField(db_index=True, max_length=120)),
                ('description', models.TextField()),
                ('best_time', models.CharField(max_length=200)),
                ('avg_budget', models.CharField(help_text='e.g., ₹2,000-₹4,500 per day', max_length=200)),
                ('cover_image', models.URLField(blank=True, max_length=500)),
                ('tourist_spots', models.JSONField(blank=True, default=list)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'ordering': ['name'],
                'unique_together': {('name', 'country')},
                'indexes': [models.Index(fields=['name'], name='user_destin_name_987ccf_idx'), models.Index(fields=['country'], name='user_destin_country_4882ef_idx')],
            },
        ),
    ]
