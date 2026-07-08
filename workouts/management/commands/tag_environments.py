"""
Management command to re-tag existing WorkoutProgram rows with the
correct environment (home / gym / both) based on the exercise name.

Usage:
    python manage.py tag_environments            # apply changes
    python manage.py tag_environments --dry-run  # preview only, no save
"""

from django.core.management.base import BaseCommand
from workouts.models import WorkoutProgram


# Exercises that REQUIRE gym equipment (barbells, machines, cables, racks)
GYM_ONLY_KEYWORDS = [
    'barbell',
    'machine',
    'cable',
    'smith',
    'leg press',
    'lat pulldown',
    'pulldown',
    'preacher',
    'hack squat',
    'chest press machine',
    'pec deck',
    'seated row',
    'deadlift',
    'bench press',
]

# Exercises that need little/no equipment and are easy to do at home
HOME_ONLY_KEYWORDS = [
    'push-up',
    'push up',
    'pushup',
    'bodyweight',
    'walking lunge',
    'plank',
    'crunch',
    'sit-up',
    'sit up',
    'burpee',
    'jump rope',
    'mountain climber',
    'air squat',
]

# Everything else (dumbbell work, bands, pull-ups w/ bar, cardio, etc.)
# defaults to 'both' since it's flexible equipment many people also
# have (or can substitute) at home.


class Command(BaseCommand):
    help = 'Re-tags WorkoutProgram.environment based on exercise name keywords'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would change without saving.',
        )

    def classify(self, exercise_name):
        name = exercise_name.lower()

        for kw in GYM_ONLY_KEYWORDS:
            if kw in name:
                return 'gym'

        for kw in HOME_ONLY_KEYWORDS:
            if kw in name:
                return 'home'

        return 'both'

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        programs = WorkoutProgram.objects.all()

        changed = 0
        unchanged = 0

        for program in programs:
            new_env = self.classify(program.exercise_name)
            if new_env != program.environment:
                self.stdout.write(
                    f'{program.exercise_name!r}: '
                    f'{program.environment} -> {new_env}'
                )
                if not dry_run:
                    program.environment = new_env
                    program.save(update_fields=['environment'])
                changed += 1
            else:
                unchanged += 1

        self.stdout.write(self.style.SUCCESS(
            f'\nDone. {changed} changed, {unchanged} unchanged.'
            + (' (dry run, nothing saved)' if dry_run else '')
        ))