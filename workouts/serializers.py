from rest_framework import serializers
from .models import WorkoutProgram, ExerciseProgress, WorkoutCompletion


class WorkoutProgramSerializer(serializers.ModelSerializer):
    fitness_goal_display = serializers.CharField(
        source='get_fitness_goal_display', read_only=True
    )
    day_name_display = serializers.CharField(
        source='get_day_name_display', read_only=True
    )
    workout_type_display = serializers.CharField(
        source='get_workout_type_display', read_only=True
    )

    class Meta:
        model = WorkoutProgram
        fields = [
            'id',
            'fitness_goal',
            'fitness_goal_display',
            'day_name',
            'day_name_display',
            'workout_type',
            'workout_type_display',
            'environment',
            'exercise_name',
            'sets',
            'reps',
            'rest_time',
            'exercise_description',
            'media_url',
        ]


class ExerciseProgressSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    exercise_name = serializers.CharField(
        source='workout.exercise_name', read_only=True
    )

    class Meta:
        model = ExerciseProgress
        fields = [
            'id',
            'username',
            'exercise_name',
            'completed',
            'completed_at',
        ]


class WorkoutCompletionSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    day_display = serializers.CharField(source='get_day_name_display', read_only=True)

    class Meta:
        model = WorkoutCompletion
        fields = [
            'id',
            'username',
            'day_name',
            'day_display',
            'completed_date',
            'created_at',
        ]