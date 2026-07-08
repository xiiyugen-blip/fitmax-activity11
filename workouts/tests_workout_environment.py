from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model

from users.models import UserProfile
from .models import WorkoutProgram


class WorkoutLocationSettingsTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(
            username='locationtest',
            email='locationtest@example.com',
            password='StrongPass123!'
        )
        self.client.force_login(self.user)
        self.profile = UserProfile.objects.get(user=self.user)
        self.profile.fitness_goal = 'Bulking'
        self.profile.workout_location = 'Home'
        self.profile.save(update_fields=['fitness_goal', 'workout_location'])

        WorkoutProgram.objects.create(
            fitness_goal='bulking',
            day_name='monday',
            workout_type='push',
            environment='gym',
            exercise_name='Bench Press',
            sets=3,
            reps='10',
        )
        WorkoutProgram.objects.create(
            fitness_goal='bulking',
            day_name='monday',
            workout_type='push',
            environment='home',
            exercise_name='Push-ups',
            sets=3,
            reps='12',
        )

    def test_settings_change_to_gym_updates_workout_plan(self):
        response = self.client.post(reverse('users:settings'), {
            'form_type': 'location',
            'workout_location': 'Gym',
        }, follow=True)
        self.assertEqual(response.status_code, 200)

        self.profile.refresh_from_db()
        self.assertEqual(self.profile.workout_location, 'Gym')

        response = self.client.get(reverse('workouts:api_day', args=['monday']), {'goal': 'bulking'})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        exercise_names = [ex['exercise_name'] for ex in data['exercises']]
        self.assertIn('Bench Press', exercise_names)
        self.assertNotIn('Push-ups', exercise_names)

    def test_settings_change_to_home_updates_workout_plan(self):
        self.profile.workout_location = 'Gym'
        self.profile.save(update_fields=['workout_location'])

        response = self.client.post(reverse('users:settings'), {
            'form_type': 'location',
            'workout_location': 'Home',
        }, follow=True)
        self.assertEqual(response.status_code, 200)

        self.profile.refresh_from_db()
        self.assertEqual(self.profile.workout_location, 'Home')

        response = self.client.get(reverse('workouts:api_day', args=['monday']), {'goal': 'bulking'})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        exercise_names = [ex['exercise_name'] for ex in data['exercises']]
        environments = [ex.get('environment') for ex in data['exercises']]
        self.assertIn('Push-ups', exercise_names)
        # Ensure no gym-only exercises are returned when location is Home
        self.assertNotIn('gym', environments)
