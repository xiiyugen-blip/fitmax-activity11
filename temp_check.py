import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Project.settings')
django.setup()
from django.contrib.auth import get_user_model
from workouts.models import WorkoutProgram, WorkoutCompletion, ExerciseProgress
from django.test import Client
from django.urls import reverse
import uuid

User = get_user_model()
username = 'tester_' + uuid.uuid4().hex[:8]
u = User.objects.create_user(username=username, password='test123')
wp = WorkoutProgram.objects.create(
    fitness_goal='bulking',
    day_name='monday',
    workout_type='push',
    exercise_name='Push Day',
    sets=3,
    reps='10',
    rest_time='60 sec',
)
c = Client()
ok = c.login(username=username, password='test123')
url = reverse('workouts:complete_day')
res = c.post(url, {'goal': 'bulking', 'day': 'monday'})
page_url = reverse('workouts:day_detail', args=['bulking', 'monday'])
page = c.get(page_url)
print('login', ok)
print('post status', res.status_code)
print('post content', res.content.decode())
print('completions', list(WorkoutCompletion.objects.filter(user=u).values('day_name', 'completed_date')))
print('progress', list(ExerciseProgress.objects.filter(user=u).values('workout_id', 'completed', 'completed_at')))
body = page.content.decode()
print('page_contains Completed Today', 'Completed Today' in body)
idx = body.find('<button id="markDayDone"')
print('button_snippet', body[idx:idx+260])
print('snippet around badge', body[max(0, body.find('Completed Today')-120):body.find('Completed Today')+120])
