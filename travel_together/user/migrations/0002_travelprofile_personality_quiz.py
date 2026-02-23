from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('user', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='travelprofile',
            name='personality_type',
            field=models.CharField(
                choices=[
                    ('Explorer', 'Explorer'),
                    ('Planner', 'Planner'),
                    ('Connector', 'Connector'),
                    ('Cultural', 'Cultural'),
                    ('Balanced', 'Balanced'),
                ],
                default='Balanced',
                max_length=20,
                verbose_name='Travel Personality',
            ),
        ),
        migrations.AddField(
            model_name='travelprofile',
            name='quiz_q1',
            field=models.CharField(
                blank=True,
                choices=[
                    ('spontaneous', 'I love spontaneous plans'),
                    ('planned', 'I prefer structured itineraries'),
                ],
                max_length=20,
                null=True,
            ),
        ),
        migrations.AddField(
            model_name='travelprofile',
            name='quiz_q2',
            field=models.CharField(
                blank=True,
                choices=[
                    ('adventure', 'Adventure and thrill activities'),
                    ('comfort', 'Comfort and relaxed experiences'),
                ],
                max_length=20,
                null=True,
            ),
        ),
        migrations.AddField(
            model_name='travelprofile',
            name='quiz_q3',
            field=models.CharField(
                blank=True,
                choices=[
                    ('social', 'Meeting new people and group vibes'),
                    ('solo', 'Quiet and independent travel moments'),
                ],
                max_length=20,
                null=True,
            ),
        ),
        migrations.AddField(
            model_name='travelprofile',
            name='quiz_q4',
            field=models.CharField(
                blank=True,
                choices=[
                    ('culture', 'Museums, history, and local culture'),
                    ('nature', 'Nature, landscapes, and outdoors'),
                ],
                max_length=20,
                null=True,
            ),
        ),
    ]
