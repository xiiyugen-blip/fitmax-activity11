from django.test import TestCase, override_settings
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.core import mail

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
                'fitness_goal': 'Bulking',
                'fitness_level': 'Intermediate',
            },
        )

        self.assertRedirects(response, reverse('users:onboarding'))

        user = get_user_model().objects.get(username='newuser')
        profile = UserProfile.objects.get(user=user)

        self.assertEqual(profile.age, 28)
        self.assertEqual(profile.gender, 'Male')
        self.assertEqual(profile.height_cm, 180.0)
        self.assertEqual(profile.weight_kg, 75.0)
        self.assertEqual(profile.fitness_goal, 'Bulking')
        self.assertEqual(profile.fitness_level, 'Intermediate')
        self.assertFalse(profile.is_completed)
        self.assertAlmostEqual(profile.bmi, 23.15, places=2)

    def test_settings_page_can_enable_login_otp_requirement(self):
        user = get_user_model().objects.create_user(
            username='otpuser',
            email='otpuser@example.com',
            password='StrongPass123!',
        )
        self.client.force_login(user)

        response = self.client.post(
            reverse('users:settings'),
            {
                'form_type': 'login_otp',
                'enable_login_otp': 'on',
            },
        )

        self.assertRedirects(response, reverse('users:settings'))
        user_profile = UserProfile.objects.get(user=user)
        self.assertTrue(user_profile.require_login_otp)

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_forgot_password_sends_otp_to_the_email_provided_by_the_user(self):
        user = get_user_model().objects.create_user(
            username='resetuser',
            email='account@example.com',
            password='StrongPass123!',
        )

        mail.outbox = []

        response = self.client.post(
            reverse('security:forgot_password'),
            {
                'username': 'resetuser',
                'password': 'StrongPass123!',
                'email': 'provided@example.com',
            },
        )

        self.assertRedirects(response, reverse('security:verify_otp'))
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['provided@example.com'])

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_resend_otp_uses_the_email_from_the_reset_session(self):
        user = get_user_model().objects.create_user(
            username='resenduser',
            email='account@example.com',
            password='StrongPass123!',
        )
        session = self.client.session
        session['password_reset_user_id'] = user.id
        session['otp_verified'] = False
        session.save()

        mail.outbox = []

        response = self.client.post(
            reverse('security:resend_otp'),
            {'email': 'resend@example.com'},
        )

        self.assertRedirects(response, reverse('security:verify_otp'))
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['resend@example.com'])
