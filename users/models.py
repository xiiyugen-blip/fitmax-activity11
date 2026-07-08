from django.core.validators import FileExtensionValidator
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
		('Bulking', 'Bulking'),
		('Maintain Body Fat', 'Maintain Body Fat'),
		('Lose Weight', 'Lose Weight'),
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
	WORKOUT_LOCATION_CHOICES = [
		('Home', 'Home'),
		('Gym', 'Gym'),
	]
	HOME_EQUIPMENT_CHOICES = [
		('Bodyweight', 'No Equipment (Bodyweight Only)'),
		('Dumbbells', 'Dumbbells Only'),
	]
	WORKOUT_DAYS_CHOICES = [
		('Monday', 'Monday'),
		('Tuesday', 'Tuesday'),
		('Wednesday', 'Wednesday'),
		('Thursday', 'Thursday'),
		('Friday', 'Friday'),
		('Saturday', 'Saturday'),
		('Sunday', 'Sunday'),
	]
	workout_location = models.CharField(max_length=10, choices=WORKOUT_LOCATION_CHOICES, blank=True)
	home_equipment = models.CharField(max_length=12, choices=HOME_EQUIPMENT_CHOICES, blank=True)
	workout_days = models.JSONField(blank=True, default=list)
	bmi = models.FloatField(null=True, blank=True)
	is_completed = models.BooleanField(default=False)
	recommended_workout = models.CharField(max_length=128, blank=True)
	profile_picture = models.ImageField(
		upload_to='profile_pics/',
		blank=True,
		null=True,
		validators=[FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png'])],
	)
	require_login_otp = models.BooleanField(default=False)

	def calculate_bmi(self):
		if self.height_cm and self.weight_kg and self.height_cm > 0:
			return self.weight_kg / ((self.height_cm / 100) ** 2)
		return None

	def update_bmi(self):
		self.bmi = self.calculate_bmi()

	def update_recommendation(self):
		mapping = {
			'Bulking': 'Hypertrophy training (moderate-heavy weights)',
			'Maintain Body Fat': 'Mixed full-body workouts',
			'Lose Weight': 'Cardio (running, HIIT, jump rope)',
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