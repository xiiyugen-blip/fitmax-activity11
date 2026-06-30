from django.db import models
from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver
import json

class Profile(models.Model):
	GOAL_CHOICES = [
		('Bulking', 'Bulking'),
		('Maintenance', 'Maintenance'),
		('Getting Lean', 'Getting Lean'),
	]

	WORKOUT_DAYS_CHOICES = [
		(1, '1 Day'),
		(2, '2 Days'),
		(3, '3 Days'),
		(4, '4 Days'),
		(5, '5 Days'),
	]

	user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
	goal = models.CharField(max_length=32, choices=GOAL_CHOICES, blank=True)
	workout_days = models.PositiveSmallIntegerField(choices=WORKOUT_DAYS_CHOICES, default=3)
	workout_plan = models.TextField(blank=True)  # JSON-encoded plan

	def set_plan(self, plan_obj):
		self.workout_plan = json.dumps(plan_obj)

	def get_plan(self):
		if not self.workout_plan:
			return None
		try:
			return json.loads(self.workout_plan)
		except Exception:
			return None


class UserProfile(models.Model):
	GENDER_CHOICES = [
		('Male', 'Male'),
		('Female', 'Female'),
		('Other', 'Other'),
	]

	FITNESS_GOAL_CHOICES = [
		('Lose Weight', 'Lose Weight'),
		('Build Muscle', 'Build Muscle'),
		('Gain Weight', 'Gain Weight'),
		('Improve Fitness', 'Improve Fitness'),
	]

	FITNESS_LEVEL_CHOICES = [
		('Beginner', 'Beginner'),
		('Intermediate', 'Intermediate'),
		('Advanced', 'Advanced'),
	]

	user = models.OneToOneField(
		settings.AUTH_USER_MODEL,
		on_delete=models.CASCADE,
		related_name='user_profile',
	)
	age = models.PositiveSmallIntegerField(null=True, blank=True)
	gender = models.CharField(max_length=10, choices=GENDER_CHOICES, blank=True)
	height_cm = models.FloatField(null=True, blank=True)
	weight_kg = models.FloatField(null=True, blank=True)
	fitness_goal = models.CharField(max_length=24, choices=FITNESS_GOAL_CHOICES, blank=True)
	fitness_level = models.CharField(max_length=16, choices=FITNESS_LEVEL_CHOICES, blank=True)
	bmi = models.FloatField(null=True, blank=True)
	is_completed = models.BooleanField(default=False)
	recommended_workout = models.CharField(max_length=128, blank=True)

	def calculate_bmi(self):
		if self.height_cm and self.weight_kg and self.height_cm > 0:
			return self.weight_kg / ((self.height_cm / 100) ** 2)
		return None

	def update_bmi(self):
		self.bmi = self.calculate_bmi()

	def update_recommendation(self):
		mapping = {
			'Lose Weight': 'Cardio (running, HIIT, jump rope)',
			'Build Muscle': 'Strength training (push, pull, legs split)',
			'Gain Weight': 'Hypertrophy training (moderate-heavy weights)',
			'Improve Fitness': 'Mixed full-body workouts',
		}
		self.recommended_workout = mapping.get(self.fitness_goal, '')

	def save(self, *args, **kwargs):
		self.update_bmi()
		self.update_recommendation()
		super().save(*args, **kwargs)


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_user_profiles(sender, instance, created, **kwargs):
	if created:
		Profile.objects.create(user=instance)
		UserProfile.objects.create(user=instance)

# Create your models here.
