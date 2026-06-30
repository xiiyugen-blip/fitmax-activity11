from django.db import models
from django.conf import settings
from django.utils import timezone


class WorkoutProgram(models.Model):
    FITNESS_GOALS = [
        ('bulking', 'Bulking'),
        ('maintain', 'Maintain Body'),
        ('lose', 'Lose Weight'),
    ]

    DAYS = [
        ('monday', 'Monday'),
        ('tuesday', 'Tuesday'),
        ('wednesday', 'Wednesday'),
        ('thursday', 'Thursday'),
        ('friday', 'Friday'),
    ]

    WORKOUT_TYPES = [
        ('push', 'Push'),
        ('pull', 'Pull'),
        ('legs', 'Legs'),
        ('rest', 'Rest'),
        ('arms', 'Arms'),
    ]

    fitness_goal = models.CharField(max_length=20, choices=FITNESS_GOALS)
    day_name = models.CharField(max_length=20, choices=DAYS)
    workout_type = models.CharField(max_length=20, choices=WORKOUT_TYPES)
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