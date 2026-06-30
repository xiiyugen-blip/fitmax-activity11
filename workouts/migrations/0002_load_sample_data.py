from django.db import migrations


def load_initial_data(apps, schema_editor):
    WorkoutProgram = apps.get_model('workouts', 'WorkoutProgram')

    sample = [
        # Bulking
        ('bulking', 'monday', 'push', 'Bench Press', 4, '6-8', '90s', 'Barbell bench press.'),
        ('bulking', 'monday', 'push', 'Incline Dumbbell Press', 3, '8-10', '90s', ''),
        ('bulking', 'monday', 'push', 'Overhead Press', 4, '6-8', '90s', ''),
        ('bulking', 'monday', 'push', 'Lateral Raises', 3, '12-15', '60s', ''),
        ('bulking', 'monday', 'push', 'Tricep Pushdowns', 3, '10-12', '60s', ''),

        ('bulking', 'tuesday', 'pull', 'Deadlifts', 3, '4-6', '120s', ''),
        ('bulking', 'tuesday', 'pull', 'Pull-Ups', 4, '6-10', '90s', ''),
        ('bulking', 'tuesday', 'pull', 'Barbell Rows', 4, '6-8', '90s', ''),
        ('bulking', 'tuesday', 'pull', 'Face Pulls', 3, '12-15', '60s', ''),
        ('bulking', 'tuesday', 'pull', 'Hammer Curls', 3, '8-10', '60s', ''),

        ('bulking', 'wednesday', 'legs', 'Squats', 4, '5-8', '120s', ''),
        ('bulking', 'wednesday', 'legs', 'Romanian Deadlifts', 4, '6-8', '120s', ''),
        ('bulking', 'wednesday', 'legs', 'Leg Press', 4, '8-12', '90s', ''),
        ('bulking', 'wednesday', 'legs', 'Walking Lunges', 3, '12 each', '60s', ''),
        ('bulking', 'wednesday', 'legs', 'Calf Raises', 4, '12-20', '45s', ''),

        ('bulking', 'thursday', 'rest', 'Recovery Tips', None, '', '', 'Recovery and mobility.'),
        ('bulking', 'thursday', 'rest', 'Stretching Routine', None, '', '', ''),

        ('bulking', 'friday', 'arms', 'Barbell Curls', 4, '8-10', '60s', ''),
        ('bulking', 'friday', 'arms', 'Dumbbell Curls', 3, '10-12', '60s', ''),
        ('bulking', 'friday', 'arms', 'Skull Crushers', 3, '8-10', '60s', ''),
        ('bulking', 'friday', 'arms', 'Tricep Dips', 3, 'AMRAP', '90s', ''),
        ('bulking', 'friday', 'arms', 'Wrist Curls', 3, '12-15', '45s', ''),

        # Maintain
        ('maintain', 'monday', 'push', 'Push-Ups', 3, '12-15', '60s', ''),
        ('maintain', 'monday', 'push', 'Dumbbell Bench Press', 3, '8-12', '60s', ''),
        ('maintain', 'monday', 'push', 'Shoulder Press', 3, '8-12', '60s', ''),
        ('maintain', 'monday', 'push', 'Tricep Extensions', 3, '10-12', '60s', ''),

        ('maintain', 'tuesday', 'pull', 'Lat Pulldowns', 3, '8-12', '60s', ''),
        ('maintain', 'tuesday', 'pull', 'Seated Rows', 3, '8-12', '60s', ''),
        ('maintain', 'tuesday', 'pull', 'Dumbbell Curls', 3, '10-12', '60s', ''),

        ('maintain', 'wednesday', 'legs', 'Bodyweight Squats', 3, '15-20', '45s', ''),
        ('maintain', 'wednesday', 'legs', 'Leg Press', 3, '10-12', '60s', ''),
        ('maintain', 'wednesday', 'legs', 'Lunges', 3, '12 each', '60s', ''),
        ('maintain', 'wednesday', 'legs', 'Calf Raises', 3, '12-15', '45s', ''),

        ('maintain', 'thursday', 'rest', 'Stretching', None, '', '', ''),
        ('maintain', 'thursday', 'rest', 'Mobility Exercises', None, '', '', ''),

        ('maintain', 'friday', 'arms', 'Bicep Curls', 3, '10-12', '60s', ''),
        ('maintain', 'friday', 'arms', 'Tricep Pushdowns', 3, '10-12', '60s', ''),
        ('maintain', 'friday', 'arms', 'Forearm Exercises', 2, '12-15', '45s', ''),

        # Lose weight
        ('lose', 'monday', 'push', 'Push-Ups', 3, '15-20', '45s', ''),
        ('lose', 'monday', 'push', 'Incline Push-Ups', 3, '15-20', '45s', ''),
        ('lose', 'monday', 'push', 'Dumbbell Press', 3, '12-15', '60s', ''),
        ('lose', 'monday', 'push', 'Jumping Jacks', None, '60s', '', ''),

        ('lose', 'tuesday', 'pull', 'Resistance Band Rows', 3, '15-20', '45s', ''),
        ('lose', 'tuesday', 'pull', 'Lat Pulldowns', 3, '12-15', '60s', ''),
        ('lose', 'tuesday', 'pull', 'Battle Ropes', None, '60s', '', ''),

        ('lose', 'wednesday', 'legs', 'Squats', 3, '15-20', '60s', ''),
        ('lose', 'wednesday', 'legs', 'Jump Squats', 3, '12-15', '60s', ''),
        ('lose', 'wednesday', 'legs', 'Walking Lunges', 3, '20 total', '60s', ''),
        ('lose', 'wednesday', 'legs', 'Mountain Climbers', None, '60s', '', ''),

        ('lose', 'thursday', 'rest', 'Light Cardio', None, '', '', ''),
        ('lose', 'thursday', 'rest', 'Walking', None, '', '', ''),
        ('lose', 'thursday', 'rest', 'Stretching', None, '', '', ''),

        ('lose', 'friday', 'arms', 'Light Dumbbell Curls', 3, '12-15', '45s', ''),
        ('lose', 'friday', 'arms', 'Tricep Extensions', 3, '12-15', '45s', ''),
        ('lose', 'friday', 'arms', 'Jump Rope Intervals', None, '5x1min', '', ''),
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


def unload_data(apps, schema_editor):
    WorkoutProgram = apps.get_model('workouts', 'WorkoutProgram')
    WorkoutProgram.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ('workouts', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(load_initial_data, reverse_code=unload_data),
    ]
