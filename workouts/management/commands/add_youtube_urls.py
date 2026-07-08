from django.core.management.base import BaseCommand
from workouts.models import WorkoutProgram

YOUTUBE_URLS = {
    'Bench Press': 'https://www.youtube.com/watch?v=rT7DgCr-3pg',
    'Incline Dumbbell Press': 'https://www.youtube.com/watch?v=8iPEnn-ltC8',
    'Chest Fly': 'https://www.youtube.com/watch?v=eozdVDA78K0',
    'Tricep Pushdowns': 'https://www.youtube.com/watch?v=2-LAMcpzODU',
    'Lateral Raises': 'https://www.youtube.com/watch?v=3VcKaXpzqRo',
    'Overhead Press': 'https://www.youtube.com/watch?v=2yjwXTZQDDI',
    'Squats': 'https://www.youtube.com/watch?v=ultWZbUMPL8',
    'Deadlift': 'https://www.youtube.com/watch?v=op9kVnSso6Q',
    'Pull Ups': 'https://www.youtube.com/watch?v=eGo4IYlbE5g',
    'Bicep Curl': 'https://www.youtube.com/watch?v=ykJmrZ5v0Oo',
    'Lat Pulldown': 'https://www.youtube.com/watch?v=CAwf7n6Luuc',
    'Leg Press': 'https://www.youtube.com/watch?v=IZxyjW7MPJQ',
    'Lunges': 'https://www.youtube.com/watch?v=QOVaHwm-Q6U',
    'Leg Curl': 'https://www.youtube.com/watch?v=1Tq3QdYUuHs',
    'Seated Row': 'https://www.youtube.com/watch?v=GZbfZ033f74',
    'Bent Over Row': 'https://www.youtube.com/watch?v=FWJR5Ve8bnQ',
    'Hammer Curl': 'https://www.youtube.com/watch?v=zC3nLlEvin4',
    'Overhead Tricep Extension': 'https://www.youtube.com/watch?v=nRiJVZDpdL0',
    'Incline Press': 'https://www.youtube.com/watch?v=DbFgADa2PL8',
    'Dumbbell Press': 'https://www.youtube.com/watch?v=VmB1G1K7v94',
}


class Command(BaseCommand):
    help = 'Assign YouTube URLs to workout exercises'

    def handle(self, *args, **kwargs):
        updated = 0
        for exercise_name, url in YOUTUBE_URLS.items():
            count = WorkoutProgram.objects.filter(
                exercise_name__icontains=exercise_name,
                media_url=''
            ).update(media_url=url)
            updated += count
            if count:
                self.stdout.write(f'✅ {exercise_name} → {count} record(s) updated')

        self.stdout.write(self.style.SUCCESS(f'\nDone! {updated} exercises updated.'))