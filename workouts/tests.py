from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model

from users.models import UserProfile
from .models import WorkoutProgram


class WorkoutEnvironmentFilteringTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(
            username='envuser',
            email='envuser@example.com',
            password='StrongPass123!',
        )
        self.client.force_login(self.user)
        self.profile = UserProfile.objects.get(user=self.user)
        self.profile.fitness_goal = 'Bulking'
        self.profile.workout_location = 'Gym'
        self.profile.save(update_fields=['fitness_goal', 'workout_location'])

        WorkoutProgram.objects.create(
            fitness_goal='bulking',
            day_name='monday',
            workout_type='push',
            environment='gym',
            exercise_name='Gym Bench Press',
            sets=3,
            reps='12',
        )
        WorkoutProgram.objects.create(
            fitness_goal='bulking',
            day_name='monday',
            workout_type='push',
            environment='home',
            exercise_name='Home Push-ups',
            sets=3,
            reps='15',
        )
        WorkoutProgram.objects.create(
            fitness_goal='bulking',
            day_name='monday',
            workout_type='push',
            environment='both',
            exercise_name='Core Planks',
            sets=3,
            reps='60s',
        )

    def test_gym_user_sees_gym_and_both_workouts_only(self):
        response = self.client.get(reverse('workouts:api_day', args=['monday']), {'goal': 'bulking'})
        self.assertEqual(response.status_code, 200)

        data = response.json()
        exercise_names = [exercise['exercise_name'] for exercise in data['exercises']]

        self.assertIn('Gym Bench Press', exercise_names)
        self.assertIn('Core Planks', exercise_names)
        self.assertNotIn('Home Push-ups', exercise_names)
