from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model

from users.models import UserProfile


class UserOnboardingPreferencesTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(
            username='prefuser',
            email='prefuser@example.com',
            password='StrongPass123!',
        )
        self.client.force_login(self.user)

    def test_onboarding_preferences_requires_workout_location_and_days(self):
        response = self.client.post(
            reverse('users:onboarding_preferences'),
            {
                'workout_location': '',
                'workout_days': [],
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Please select at least one workout day.')

    def test_onboarding_preferences_saves_and_redirects(self):
        response = self.client.post(
            reverse('users:onboarding_preferences'),
            {
                'workout_location': 'Gym',
                'workout_days': ['Monday', 'Wednesday', 'Friday'],
            },
        )

        self.assertRedirects(response, reverse('users:onboarding_finish'))

        profile = UserProfile.objects.get(user=self.user)
        self.assertEqual(profile.workout_location, 'Gym')
        self.assertEqual(profile.workout_days, ['Monday', 'Wednesday', 'Friday'])
        self.assertTrue(profile.is_completed)


class WorkoutScheduleSettingsTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(
            username='scheduleuser',
            email='schedule@example.com',
            password='StrongPass123!',
        )
        self.client.force_login(self.user)

    def test_settings_requires_at_least_one_workout_day(self):
        response = self.client.post(
            reverse('users:settings'),
            {
                'form_type': 'workout_schedule',
                'workout_days': [],
            },
            follow=True,
        )

        self.assertContains(response, 'Please select at least one workout day.')
        profile = UserProfile.objects.get(user=self.user)
        self.assertEqual(profile.workout_days, [])

    def test_settings_updates_workout_schedule_successfully(self):
        response = self.client.post(
            reverse('users:settings'),
            {
                'form_type': 'workout_schedule',
                'workout_days': ['Monday', 'Wednesday', 'Friday'],
            },
            follow=True,
        )

        self.assertContains(response, 'Workout schedule updated successfully!')
        profile = UserProfile.objects.get(user=self.user)
        self.assertEqual(profile.workout_days, ['Monday', 'Wednesday', 'Friday'])


class AdminUserManagementTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.admin_user = User.objects.create_user(
            username='adminuser',
            email='admin@example.com',
            password='StrongPass123!',
            is_staff=True,
        )
        self.normal_user = User.objects.create_user(
            username='memberuser',
            email='member@example.com',
            password='StrongPass123!',
        )
        self.normal_user_2 = User.objects.create_user(
            username='memberuser2',
            email='member2@example.com',
            password='StrongPass123!',
        )

    def test_admin_can_access_user_management_page(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('users:admin_settings'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'User Management')

    def test_non_admin_is_denied_access(self):
        self.client.force_login(self.normal_user)
        response = self.client.get(reverse('users:admin_settings'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Access denied')

    def test_admin_cannot_delete_their_own_account(self):
        self.client.force_login(self.admin_user)
        response = self.client.post(
            reverse('users:admin_settings'),
            {'action': 'delete_user', 'user_id': self.admin_user.id},
        )

        self.assertRedirects(response, reverse('users:admin_settings'))
        self.assertTrue(get_user_model().objects.filter(id=self.admin_user.id).exists())

    def test_admin_can_bulk_delete_selected_users(self):
        self.client.force_login(self.admin_user)
        response = self.client.post(
            reverse('users:admin_settings'),
            {
                'action': 'delete_selected',
                'selected_user_ids': [str(self.normal_user.id), str(self.normal_user_2.id)],
            },
        )

        self.assertRedirects(response, reverse('users:admin_settings'))
        self.assertFalse(get_user_model().objects.filter(id=self.normal_user.id).exists())
        self.assertFalse(get_user_model().objects.filter(id=self.normal_user_2.id).exists())
