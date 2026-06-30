from datetime import datetime, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from food_track.models import FoodRecord
from users.models import Profile, UserProfile


class NutritionProgressViewTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='tester', password='secret123')
        Profile.objects.filter(user=self.user).update(goal='Maintenance')
        UserProfile.objects.filter(user=self.user).update(fitness_goal='Improve Fitness', bmi=24.5)

    def test_nutrition_progress_page_shows_weekly_summary(self):
        today = timezone.localdate()
        week_start = today - timedelta(days=today.weekday())

        FoodRecord.objects.create(user=self.user, name='Breakfast', calories=450, amount='1 bowl', protein_estimated=30)
        FoodRecord.objects.create(user=self.user, name='Lunch', calories=600, amount='1 plate', protein_estimated=35)

        first_day = timezone.make_aware(datetime.combine(week_start, datetime.min.time()))
        second_day = timezone.make_aware(datetime.combine(week_start + timedelta(days=1), datetime.min.time()))

        FoodRecord.objects.filter(pk__in=[1, 2]).update(created_at=first_day)
        FoodRecord.objects.create(user=self.user, name='Dinner', calories=900, amount='1 serving', protein_estimated=40, created_at=second_day)

        self.client.force_login(self.user)
        response = self.client.get(reverse('food_track:nutrition_progress'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Nutrition Progress')
        self.assertContains(response, 'Weekly Nutrition Report')
