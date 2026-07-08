from django.contrib import admin
from .models import WorkoutProgram
from .models import ExerciseProgress


@admin.register(WorkoutProgram)
class WorkoutProgramAdmin(admin.ModelAdmin):
    list_display = ('exercise_name', 'fitness_goal', 'environment', 'day_name', 'workout_type', 'sets', 'reps')
    list_filter = ('fitness_goal', 'environment', 'day_name', 'workout_type')
    search_fields = ('exercise_name', 'exercise_description')


@admin.register(ExerciseProgress)
class ExerciseProgressAdmin(admin.ModelAdmin):
    list_display = ('user', 'workout', 'completed', 'completed_at')
    list_filter = ('completed', 'completed_at')
    search_fields = ('user__username', 'workout__exercise_name')
