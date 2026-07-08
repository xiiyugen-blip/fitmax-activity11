from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('workouts', '0006_workoutcompletion'),
    ]

    operations = [
        migrations.AddField(
            model_name='workoutprogram',
            name='environment',
            field=models.CharField(choices=[('gym', 'Gym'), ('home', 'Home'), ('both', 'Both')], default='both', max_length=10),
        ),
    ]
