from django.db import migrations


def add_weekend(apps, schema_editor):
    WorkoutProgram = apps.get_model('workouts', 'WorkoutProgram')
    sample = [
        # Saturday / Sunday for Bulking
        ('bulking', 'saturday', 'legs', 'Optional Cardio', None, '', '', 'Light cardio or core work'),
        ('bulking', 'sunday', 'rest', 'Full Rest', None, '', '', 'Rest and recovery'),

        # Maintain
        ('maintain', 'saturday', 'legs', 'Light Cardio', None, '', '', '20-30 minutes light cardio'),
        ('maintain', 'sunday', 'rest', 'Full Rest', None, '', '', 'Rest and mobility'),

        # Lose
        ('lose', 'saturday', 'legs', 'Cardio & HIIT', None, '', '', 'Intervals or steady-state cardio'),
        ('lose', 'sunday', 'rest', 'Full Rest', None, '', '', 'Recovery and stretching'),
    ]

    for fitness_goal, day_name, workout_type, name, sets, reps, rest, desc in sample:
        WorkoutProgram.objects.create(
            fitness_goal=fitness_goal,
            day_name=day_name,
            workout_type=workout_type,
            exercise_name=name,
            sets=sets,
            reps=reps,
            rest_time=rest,
            exercise_description=desc,
        )


def remove_weekend(apps, schema_editor):
    WorkoutProgram = apps.get_model('workouts', 'WorkoutProgram')
    WorkoutProgram.objects.filter(exercise_name__in=['Optional Cardio','Full Rest','Light Cardio','Cardio & HIIT']).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('workouts', '0004_alter_exerciseprogress_completed_at_and_more'),
    ]

    operations = [
        migrations.RunPython(add_weekend, reverse_code=remove_weekend),
    ]
