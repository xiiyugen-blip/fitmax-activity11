"""
Adds the exercises needed for the new Push -> Pull -> Legs&Core -> Arms
-> Choice -> Cardio -> Rest rotation, since Core, Cardio, and Choice
barely existed before, and Home options were thin overall.

Safe to re-run — uses get_or_create so it won't duplicate rows.

Usage:
    python manage.py seed_workout_extras
"""

from django.core.management.base import BaseCommand
from workouts.models import WorkoutProgram

GOALS = ['bulking', 'maintain', 'lose']

# (workout_type, day_name, environment, exercise_name, sets, reps, rest, description)
EXTRA_EXERCISES = [
    # ── CORE (pairs with Legs on "Legs & Core Day") ──
    ('core', 'wednesday', 'home', 'Plank', 3, '30-45s', '45s', 'Hold a straight-body plank, engaging your core throughout.'),
    ('core', 'wednesday', 'home', 'Russian Twists', 3, '15-20 each side', '45s', 'Seated twist, tapping the floor on each side.'),
    ('core', 'wednesday', 'home', 'Bicycle Crunches', 3, '15-20 each side', '45s', 'Alternate elbow-to-knee crunches in a pedaling motion.'),
    ('core', 'wednesday', 'home', 'Leg Raises', 3, '12-15', '45s', 'Lying leg raises, keeping lower back pressed to the floor.'),
    ('core', 'wednesday', 'gym', 'Cable Woodchoppers', 3, '12-15 each side', '60s', 'Rotational core movement using a cable machine.'),
    ('core', 'wednesday', 'gym', 'Hanging Knee Raises', 3, '10-15', '60s', 'Hang from a pull-up bar and raise knees to chest.'),

    # ── ARMS (some extra home variety) ──
    ('arms', 'thursday', 'home', 'Diamond Push-Ups', 3, '10-15', '60s', 'Close-grip push-ups targeting triceps.'),
    ('arms', 'thursday', 'home', 'Chair Dips', 3, '10-15', '60s', 'Triceps dips using a sturdy chair or low bench.'),
    ('arms', 'thursday', 'home', 'Resistance Band Curls', 3, '12-15', '45s', 'Bicep curls using a resistance band anchored under your feet.'),

    # ── PULL (extra home variety) ──
    ('pull', 'tuesday', 'home', 'Towel Rows', 3, '12-15', '60s', 'Rows using a towel looped around a sturdy anchor point.'),
    ('pull', 'tuesday', 'home', 'Superman Rows', 3, '12-15', '45s', 'Lying face-down, mimic a rowing motion to work the back.'),
    ('pull', 'tuesday', 'home', 'Doorframe Rows', 3, '12-15', '60s', 'Use a sturdy doorframe or table edge to row your bodyweight.'),

    # ── PUSH (extra home variety) ──
    ('push', 'monday', 'home', 'Pike Push-Ups', 3, '8-12', '60s', 'Hips high push-up variation targeting shoulders.'),
    ('push', 'monday', 'home', 'Decline Push-Ups', 3, '10-15', '60s', 'Feet elevated push-ups for extra upper-chest emphasis.'),

    # ── LEGS (extra home variety) ──
    ('legs', 'wednesday', 'home', 'Wall Sit', 3, '30-45s', '45s', 'Static wall sit hold for quad endurance.'),
    ('legs', 'wednesday', 'home', 'Glute Bridges', 3, '15-20', '45s', 'Hip thrust movement targeting glutes and hamstrings.'),
    ('legs', 'wednesday', 'home', 'Bulgarian Split Squats', 3, '10-12 each leg', '60s', 'Rear-foot-elevated split squat using a chair or step.'),

    # ── CARDIO (dedicated Cardio Day) ──
    ('cardio', 'saturday', 'both', 'Jump Rope', 5, '1 min rounds', '30s', 'Steady-pace jump rope intervals.'),
    ('cardio', 'saturday', 'home', 'Jumping Jacks', 4, '45s', '30s', 'Full-body cardio movement, no equipment needed.'),
    ('cardio', 'saturday', 'home', 'High Knees', 4, '45s', '30s', 'Fast-paced running in place, driving knees up.'),
    ('cardio', 'saturday', 'both', 'Running / Jogging', 1, '20-30 min', '-', 'Steady-state cardio outdoors or on a treadmill.'),
    ('cardio', 'saturday', 'gym', 'Stationary Bike Intervals', 6, '1 min hard / 1 min easy', '-', 'Interval cycling on a stationary bike.'),
    ('cardio', 'saturday', 'gym', 'Rowing Machine', 1, '15-20 min', '-', 'Steady or interval rowing for full-body cardio.'),

    # ── CHOICE (flexible "your choice" day) ──
    ('choice', 'friday', 'both', 'Full Body Circuit (Your Choice)', 3, 'Your pace', '60s', 'Pick 3-4 exercises you enjoy and circuit them together — this day is meant to be flexible.'),
    ('choice', 'friday', 'home', 'Active Recovery Walk', 1, '20-30 min', '-', 'Easy-paced walk to stay active without added strain.'),
    ('choice', 'friday', 'both', 'Mobility & Stretching Flow', 1, '15-20 min', '-', 'Full-body mobility and stretching routine of your choosing.'),

    # ── REST (make sure every goal has at least one rest entry) ──
    ('rest', 'sunday', 'both', 'Rest Day', 0, '-', '-', 'Take the day off training. Light walking or stretching is optional.'),
]


class Command(BaseCommand):
    help = 'Seeds Core, Cardio, Choice, and extra Home exercises for all fitness goals.'

    def handle(self, *args, **options):
        created = 0
        skipped = 0

        for goal in GOALS:
            for (workout_type, day_name, environment, name, sets, reps, rest, desc) in EXTRA_EXERCISES:
                obj, was_created = WorkoutProgram.objects.get_or_create(
                    fitness_goal=goal,
                    workout_type=workout_type,
                    exercise_name=name,
                    defaults={
                        'day_name': day_name,
                        'environment': environment,
                        'sets': sets or None,
                        'reps': reps,
                        'rest_time': rest,
                        'exercise_description': desc,
                    },
                )
                if was_created:
                    created += 1
                else:
                    skipped += 1

        self.stdout.write(self.style.SUCCESS(
            f'Done. {created} exercises created, {skipped} already existed.'
        ))