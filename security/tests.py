from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model

from users.models import UserProfile


class RegistrationTests(TestCase):
    def test_create_account_collects_profile_and_calculates_bmi(self):
        response = self.client.post(
            reverse('security:register'),
            {
                'username': 'newuser',
                'email': 'newuser@example.com',
                'password1': 'StrongPass123!',
                'password2': 'StrongPass123!',
                'age': '28',
                'gender': 'Male',
                'height_cm': '180',
                'weight_kg': '75',
                'fitness_goal': 'Lose Weight',
                'fitness_level': 'Intermediate',
            },
        )

        self.assertRedirects(response, reverse('users:dashboard'))

        user = get_user_model().objects.get(username='newuser')
        profile = UserProfile.objects.get(user=user)

        self.assertEqual(profile.age, 28)
        self.assertEqual(profile.gender, 'Male')
        self.assertEqual(profile.height_cm, 180.0)
        self.assertEqual(profile.weight_kg, 75.0)
        self.assertEqual(profile.fitness_goal, 'Lose Weight')
        self.assertEqual(profile.fitness_level, 'Intermediate')
        self.assertTrue(profile.is_completed)
        self.assertAlmostEqual(profile.bmi, 23.15, places=2)
