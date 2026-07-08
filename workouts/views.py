import random
from django.shortcuts import render
from .models import WorkoutProgram, ExerciseProgress, WorkoutCompletion
from django.http import Http404, JsonResponse, HttpResponse
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import ensure_csrf_cookie
from django.utils import timezone
from django.core.paginator import Paginator


def _map_profile_goal_to_internal(goal_str):
    if not goal_str:
        return 'bulking'
    g = goal_str.lower()
    if 'bulk' in g or 'build' in g or 'gain' in g:
        return 'bulking'
    if 'lose' in g or 'lean' in g:
        return 'lose'
    if 'maintain' in g or 'maintenance' in g or 'fitness' in g:
        return 'maintain'
    return 'bulking'


def _get_user_workout_environment(request):
    if not request.user.is_authenticated:
        return None
    try:
        profile = getattr(request.user, 'user_profile', None)
        env = profile.workout_location if profile else None
    except Exception:
        env = None
    if env:
        env = env.lower()
    return env


def _get_user_home_equipment(request):
    if not request.user.is_authenticated:
        return None
    try:
        profile = getattr(request.user, 'user_profile', None)
        equipment = profile.home_equipment if profile else None
    except Exception:
        equipment = None
    if equipment:
        equipment = equipment.lower()
    return equipment


def _filter_workouts_by_environment(queryset, environment, equipment=None):
    if environment == 'gym':
        return queryset.filter(environment__in=['gym', 'both'])
    if environment == 'home':
        qs = queryset.filter(environment__in=['home', 'both'])
        if equipment == 'dumbbells':
            # Dumbbell users can also do bodyweight-only moves
            qs = qs.filter(equipment__in=['none', 'dumbbells'])
        else:
            # Default to bodyweight-only if no equipment set
            qs = qs.filter(equipment='none')
        return qs
    return queryset


@ensure_csrf_cookie
def programs(request):
    goal = request.GET.get('goal') or request.session.get('fitness_goal')
    if request.user.is_authenticated and not goal:
        try:
            goal_raw = getattr(request.user, 'profile', None) and request.user.profile.goal
        except Exception:
            goal_raw = None
        if not goal_raw:
            try:
                goal_raw = getattr(request.user, 'user_profile', None) and request.user.user_profile.fitness_goal
            except Exception:
                goal_raw = None
        goal = _map_profile_goal_to_internal(goal_raw)

    if not goal:
        goal = 'bulking'
    request.session['fitness_goal'] = goal

    # ── SEARCH & FILTER ──────────────────────────────────────
    search_query = request.GET.get('q', '').strip()
    filter_type  = request.GET.get('workout_type', '')
    user_env = _get_user_workout_environment(request)
    user_equipment = _get_user_home_equipment(request)

    base_qs = WorkoutProgram.objects.filter(fitness_goal=goal)
    base_qs = _filter_workouts_by_environment(base_qs, user_env, user_equipment)
    qs = base_qs

    if search_query:
        qs = qs.filter(exercise_name__icontains=search_query)
    if filter_type:
        qs = qs.filter(workout_type=filter_type)

    # ── PAGINATION ───────────────────────────────────────────
    paginator = Paginator(qs.order_by('day_name', 'id'), 5)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # ── DAYS ─────────────────────────────────────────────────
    days = []
    day_order = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
    completed_today = set()
    if request.user.is_authenticated:
        today = timezone.localdate()
        completed_today = set(
            WorkoutCompletion.objects.filter(
                user=request.user, completed_date=today
            ).values_list('day_name', flat=True)
        )

    for d in day_order:
        day_entries = base_qs.filter(day_name=d)
        if day_entries.exists():
            days.append({
                'day_key': d,
                'day_label': dict(WorkoutProgram.DAYS).get(d, d).title(),
                'workout_type': day_entries.first().workout_type,
                'completed': d in completed_today,
            })

    return render(request, 'workouts/programs.html', {
        'days': days,
        'goal': goal,
        'page_obj': page_obj,
        'search_query': search_query,
        'filter_type': filter_type,
        'workout_types': WorkoutProgram.WORKOUT_TYPES,
    })


def day_detail(request, goal, day):
    qs = WorkoutProgram.objects.filter(fitness_goal=goal, day_name=day)
    qs = _filter_workouts_by_environment(qs, _get_user_workout_environment(request), _get_user_home_equipment(request))
    if not qs.exists():
        raise Http404('No exercises for this day/goal')

    exercises = qs.order_by('id')

    completed_ids = set()
    day_completed = False
    if request.user.is_authenticated:
        completed_ids = set(ExerciseProgress.objects.filter(user=request.user, workout__in=exercises).values_list('workout_id', flat=True))
        day_completed = WorkoutCompletion.objects.filter(user=request.user, day_name=day, completed_date=timezone.localdate()).exists()

    return render(request, 'workouts/day_detail.html', {
        'exercises': exercises,
        'goal': goal,
        'day': day,
        'completed_ids': completed_ids,
        'day_completed': day_completed,
    })


@require_POST
def toggle_progress(request):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'auth_required'}, status=403)

    ex_id = request.POST.get('ex_id')
    action = request.POST.get('action', 'toggle')
    try:
        ex = WorkoutProgram.objects.get(id=ex_id)
    except WorkoutProgram.DoesNotExist:
        return JsonResponse({'error': 'not_found'}, status=404)

    prog, created = ExerciseProgress.objects.get_or_create(user=request.user, workout=ex)
    if action == 'complete':
        if prog.completed and prog.completed_at.date() == timezone.localdate():
            return JsonResponse({'status': 'already_completed', 'ex_id': ex_id})
        prog.completed = True
        prog.completed_at = timezone.now()
        prog.save()
        return JsonResponse({'status': 'completed', 'ex_id': ex_id})
    if action == 'incomplete':
        prog.delete()
        return JsonResponse({'status': 'incomplete', 'ex_id': ex_id})

    prog.completed = not prog.completed
    prog.completed_at = timezone.now()
    prog.save()
    return JsonResponse({'status': 'toggled', 'ex_id': ex_id, 'completed': prog.completed})


@require_POST
@login_required
def complete_day(request):
    goal = request.POST.get('goal')
    day_name = request.POST.get('day')
    if not goal or not day_name:
        return JsonResponse({'error': 'missing_fields'}, status=400)

    workouts = WorkoutProgram.objects.filter(fitness_goal=goal, day_name=day_name)
    workouts = _filter_workouts_by_environment(workouts, _get_user_workout_environment(request), _get_user_home_equipment(request))
    if not workouts.exists():
        return JsonResponse({'error': 'not_found'}, status=404)

    today = timezone.localdate()
    completion, created = WorkoutCompletion.objects.get_or_create(
        user=request.user,
        day_name=day_name,
        completed_date=today,
    )
    if not created:
        return JsonResponse({'error': 'already_completed', 'message': 'Workout already completed today.'}, status=400)

    for workout in workouts:
        prog, _ = ExerciseProgress.objects.get_or_create(user=request.user, workout=workout)
        prog.completed = True
        prog.completed_at = timezone.now()
        prog.save()

    quote = random.choice([
        'Consistency beats perfection. Keep going!',
        'Every workout makes you stronger than yesterday.',
        'Small progress every day leads to big results.',
        'Success starts with showing up. Great job!',
        'Stay consistent. Your future self will thank you.',
    ])

    return JsonResponse({'status': 'completed', 'quote': quote})


@ensure_csrf_cookie
def api_day(request, day):
    goal = request.GET.get('goal') or request.session.get('fitness_goal')
    if request.user.is_authenticated and not goal:
        try:
            goal_raw = getattr(request.user, 'profile', None) and request.user.profile.goal
        except Exception:
            goal_raw = None
        if not goal_raw:
            try:
                goal_raw = getattr(request.user, 'user_profile', None) and request.user.user_profile.fitness_goal
            except Exception:
                goal_raw = None
        goal = _map_profile_goal_to_internal(goal_raw)

    if not goal:
        goal = 'bulking'

    qs = WorkoutProgram.objects.filter(fitness_goal=goal, day_name=day)
    qs = _filter_workouts_by_environment(qs, _get_user_workout_environment(request), _get_user_home_equipment(request))
    items = []
    for ex in qs.order_by('id'):
        items.append({
            'id': ex.id,
            'exercise_name': ex.exercise_name,
            'environment': ex.environment,
            'equipment': ex.equipment,
            'sets': ex.sets,
            'reps': ex.reps,
            'rest_time': ex.rest_time,
            'description': ex.exercise_description,
            'media_url': ex.media_url,
        })

    completed = []
    if request.user.is_authenticated and items:
        completed = list(ExerciseProgress.objects.filter(
            user=request.user, workout__in=qs
        ).values_list('workout_id', flat=True))

    return JsonResponse({'day': day, 'goal': goal, 'exercises': items, 'completed_ids': completed})


from firebase_config import db

def test_firebase(request):
    db.collection("test").add({
        "message": "Hello from Django!",
        "status": "Connected"
    })
    return HttpResponse("Firebase Connected!")


# ─── REST API VIEWS ───────────────────────────────────────────
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from .serializers import (
    WorkoutProgramSerializer,
    ExerciseProgressSerializer,
    WorkoutCompletionSerializer,
)


@api_view(['GET', 'POST'])
def api_workout_programs(request):
    if request.method == 'GET':
        queryset = WorkoutProgram.objects.all()
        fitness_goal = request.query_params.get('fitness_goal')
        day_name = request.query_params.get('day_name')
        environment = request.query_params.get('environment')
        if fitness_goal:
            queryset = queryset.filter(fitness_goal=fitness_goal)
        if day_name:
            queryset = queryset.filter(day_name=day_name)
        if environment in ['gym', 'home']:
            queryset = queryset.filter(environment=environment)
        elif request.user.is_authenticated:
            user_env = _get_user_workout_environment(request)
            user_equipment = _get_user_home_equipment(request)
            queryset = _filter_workouts_by_environment(queryset, user_env, user_equipment)
        serializer = WorkoutProgramSerializer(queryset, many=True)
        return Response(serializer.data)

    elif request.method == 'POST':
        serializer = WorkoutProgramSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
def api_workout_program_detail(request, pk):
    try:
        program = WorkoutProgram.objects.get(pk=pk)
    except WorkoutProgram.DoesNotExist:
        return Response({'error': 'Workout program not found.'}, status=status.HTTP_404_NOT_FOUND)
    serializer = WorkoutProgramSerializer(program)
    return Response(serializer.data)


@api_view(['GET'])
def api_exercise_progress(request):
    queryset = ExerciseProgress.objects.select_related('user', 'workout').all()
    serializer = ExerciseProgressSerializer(queryset, many=True)
    return Response(serializer.data)


@api_view(['GET'])
def api_workout_completions(request):
    queryset = WorkoutCompletion.objects.select_related('user').all()
    serializer = WorkoutCompletionSerializer(queryset, many=True)
    return Response(serializer.data)