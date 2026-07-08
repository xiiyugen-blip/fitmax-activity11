from django.db import models
from django.conf import settings
from django.utils import timezone


class WorkoutProgram(models.Model):
    FITNESS_GOALS = [
        ('bulking', 'Bulking'),
        ('maintain', 'Maintain Body'),
        ('lose', 'Lose Weight'),
    ]

    ENVIRONMENT_CHOICES = [
        ('gym', 'Gym'),
        ('home', 'Home'),
        ('both', 'Both'),
    ]

    EQUIPMENT_CHOICES = [
        ('none', 'No Equipment'),
        ('dumbbells', 'Dumbbells'),
        ('gym', 'Gym Equipment'),
    ]

    DAYS = [
        ('monday', 'Monday'),
        ('tuesday', 'Tuesday'),
        ('wednesday', 'Wednesday'),
        ('thursday', 'Thursday'),
        ('friday', 'Friday'),
        ('saturday', 'Saturday'),
        ('sunday', 'Sunday'),
    ]

    # NOTE: 'core' pairs with 'legs' for Legs & Core day.
    # 'cardio' is a dedicated cardio-session day.
    # 'choice' is a flexible day the user can fill in however they like.
    WORKOUT_TYPES = [
        ('push', 'Push'),
        ('pull', 'Pull'),
        ('legs', 'Legs'),
        ('core', 'Core'),
        ('arms', 'Arms'),
        ('cardio', 'Cardio'),
        ('choice', 'Choice'),
        ('rest', 'Rest'),
    ]

    fitness_goal = models.CharField(max_length=20, choices=FITNESS_GOALS)
    day_name = models.CharField(max_length=20, choices=DAYS)
    workout_type = models.CharField(max_length=20, choices=WORKOUT_TYPES)
    environment = models.CharField(max_length=10, choices=ENVIRONMENT_CHOICES, default='both')
    equipment = models.CharField(max_length=12, choices=EQUIPMENT_CHOICES, default='none')
    exercise_name = models.CharField(max_length=200)
    sets = models.PositiveSmallIntegerField(null=True, blank=True)
    reps = models.CharField(max_length=50, null=True, blank=True)
    rest_time = models.CharField(max_length=50, null=True, blank=True)
    exercise_description = models.TextField(blank=True)
    media_url = models.URLField(blank=True)

    class Meta:
        verbose_name = 'Workout Program'
        verbose_name_plural = 'Workout Programs'
        ordering = ['fitness_goal', 'day_name']

    def __str__(self):
        return f"{self.get_fitness_goal_display()} - {self.get_day_name_display()} - {self.exercise_name}"


class ExerciseProgress(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    workout = models.ForeignKey(WorkoutProgram, on_delete=models.CASCADE)
    completed = models.BooleanField(default=True)
    completed_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = ('user', 'workout')

    def __str__(self):
        return f"{self.user} - {self.workout.exercise_name} - {self.completed}"


class WorkoutCompletion(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    day_name = models.CharField(max_length=20, choices=WorkoutProgram.DAYS)
    completed_date = models.DateField(default=timezone.localdate)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'day_name', 'completed_date')
        ordering = ['-completed_date']

    def __str__(self):
        return f"{self.user} - {self.get_day_name_display()} - {self.completed_date}"