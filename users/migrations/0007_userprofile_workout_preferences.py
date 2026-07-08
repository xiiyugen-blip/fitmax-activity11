from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0006_userprofile_require_login_otp'),
    ]

    operations = [
        migrations.AddField(
            model_name='userprofile',
            name='workout_location',
            field=models.CharField(blank=True, choices=[('Home', 'Home'), ('Gym', 'Gym')], max_length=10),
        ),
        migrations.AddField(
            model_name='userprofile',
            name='workout_days',
            field=models.JSONField(blank=True, default=list),
        ),
    ]
