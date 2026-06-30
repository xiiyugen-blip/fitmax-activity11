import json

from django.conf import settings
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
from django import forms
from django.db.models import Sum
from django.utils import timezone
from .models import Profile, UserProfile
from .forms import OnboardingForm, ProfileEditForm, EmailChangeForm
from food_track.models import FoodRecord
from security.models import EmailChangeOTP
from security.utils import create_email_change_otp_for_user


class GoalForm(forms.Form):
    goal = forms.ChoiceField(choices=Profile.GOAL_CHOICES, widget=forms.RadioSelect)


def make_workout_plan(goal, workout_days=3):
    workout_days = int(workout_days)
    # Minimal rule-based plan placeholders
    if goal == 'Bulking':
        return {'type': 'Bulking', 'split': '3-day Full Body'}
    if goal == 'Maintenance':
        return {'type': 'Maintenance', 'split': 'Balanced'}
    return {'type': 'Getting Lean', 'split': 'Conditioning'}


def get_workout_recommendation(goal):
    mapping = {
        'Lose Weight': 'Cardio (running, HIIT, jump rope)',
        'Build Muscle': 'Strength training (push, pull, legs split)',
        'Gain Weight': 'Hypertrophy training (moderate-heavy weights)',
        'Improve Fitness': 'Mixed full-body workouts',
    }
    return mapping.get(goal, '')


@login_required
def onboarding_view(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        form = OnboardingForm(request.POST, instance=profile)
        if form.is_valid():
            profile = form.save(commit=False)
            profile.update_bmi()
            profile.is_completed = True
            profile.update_recommendation()
            profile.save()
            return redirect('users:dashboard')
    else:
        form = OnboardingForm(instance=profile)

    return render(request, 'users/onboarding.html', {'form': form})


@login_required
def profile_view(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        form = ProfileEditForm(request.POST, instance=profile)
        if form.is_valid():
            profile = form.save(commit=False)
            profile.update_bmi()
            profile.is_completed = True
            profile.update_recommendation()
            profile.save()
            messages.success(request, 'Profile updated successfully.')
            return redirect('users:profile')
    else:
        form = ProfileEditForm(instance=profile)

    return render(
        request,
        'users/profile.html',
        {
            'form': form,
            'profile': profile,
            'recommendation': profile.recommended_workout,
        },
    )


def get_calorie_target(goal):
    if goal == 'Bulking':
        return 3000
    if goal == 'Maintenance':
        return 2200
    if goal == 'Getting Lean':
        return 1800
    return 2200


def dashboard_view(request):
    from workouts.models import WorkoutProgram, ExerciseProgress

    profile = None
    calories_target = 2200
    calories_consumed = 0
    calories_remaining = 2200
    workout_days = 3

    try:
        profile = request.user.profile
        workout_days = getattr(profile, 'workout_days', 3)
        calories_target = get_calorie_target(getattr(profile, 'goal', None))
        today = timezone.localdate()
        calories_consumed = (
            FoodRecord.objects.filter(user=request.user, created_at__date=today)
            .aggregate(total=Sum('calories'))['total'] or 0
        )
        calories_remaining = calories_target - calories_consumed
    except Exception:
        profile = None

    # ── BUSINESS DASHBOARD STATS (Activity 11) ──────────────────
    total_products = WorkoutProgram.objects.count()
    total_customers = UserProfile.objects.count()
    total_orders = ExerciseProgress.objects.count()
    recent_orders = ExerciseProgress.objects.select_related(
        'user', 'workout'
    ).order_by('-completed_at')[:5]

    return render(
        request,
        'dashboard.html',
        {
            'profile': profile,
            'calories_target': calories_target,
            'calories_consumed': calories_consumed,
            'calories_remaining': calories_remaining,
            'workout_days': workout_days,
            'firebase_config_json': json.dumps(getattr(settings, 'FIREBASE_CONFIG', {})),
            'firebase_user_id': request.user.id if request.user.is_authenticated else '',
            'firebase_current_date': timezone.localdate().isoformat(),
            'total_products': total_products,
            'total_customers': total_customers,
            'total_orders': total_orders,
            'recent_orders': recent_orders,
        },
    )


@login_required
def setup_goal(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        form = GoalForm(request.POST)
        if form.is_valid():
            goal = form.cleaned_data['goal']
            profile.goal = goal
            profile.set_plan(make_workout_plan(goal, getattr(profile, 'workout_days', 3)))
            profile.save()
            return redirect('users:dashboard')
    else:
        form = GoalForm(initial={'goal': getattr(profile, 'goal', None)})

    return render(request, 'users/setup.html', {'form': form})


@login_required
def settings_view(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)

    password_form = PasswordChangeForm(user=request.user)
    goal_form = GoalForm(initial={'goal': getattr(profile, 'goal', None)})
    email_form = EmailChangeForm(user_id=request.user.id)

    if request.method == 'POST':
        if request.POST.get('form_type') == 'password':
            password_form = PasswordChangeForm(user=request.user, data=request.POST)
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)
                messages.success(request, 'Your password has been updated successfully.')
                return redirect('users:settings')
        elif request.POST.get('form_type') == 'goal':
            goal_form = GoalForm(request.POST)
            if goal_form.is_valid():
                profile.goal = goal_form.cleaned_data['goal']
                profile.set_plan(make_workout_plan(profile.goal, getattr(profile, 'workout_days', 3)))
                profile.save()
                messages.success(request, 'Your goal has been updated successfully.')
                return redirect('users:settings')

    return render(
        request,
        'users/settings.html',
        {
            'profile': profile,
            'user_profile': user_profile,
            'password_form': password_form,
            'goal_form': goal_form,
            'email_form': email_form,
            'user': request.user,
        },
    )


@login_required
def start_email_change_view(request):
    if request.method == 'POST':
        form = EmailChangeForm(request.POST, user_id=request.user.id)
        if form.is_valid():
            new_email = form.cleaned_data['new_email']
            otp_record, email_sent = create_email_change_otp_for_user(request.user, new_email)
            if email_sent:
                request.session['email_change_user_id'] = request.user.id
                request.session['email_change_new_email'] = new_email
                request.session['email_change_otp_id'] = otp_record.id
                messages.success(request, 'A verification code has been sent to your new email address.')
                return redirect('users:verify_email_change')
            messages.error(request, 'We could not send the verification code. Please try again.')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, error)
    return redirect('users:settings')


@login_required
def verify_email_change_view(request):
    otp_id = request.session.get('email_change_otp_id')
    new_email = request.session.get('email_change_new_email')
    if not otp_id or not new_email:
        messages.error(request, 'Your email change request is no longer valid.')
        return redirect('users:settings')

    otp_record = EmailChangeOTP.objects.filter(id=otp_id, user=request.user).first()
    if not otp_record:
        messages.error(request, 'Your verification request was not found.')
        return redirect('users:settings')

    if request.method == 'POST':
        entered_otp = ''.join(request.POST.get(f'digit{i}', '') for i in range(6))
        if otp_record.is_expired():
            messages.error(request, 'The verification code has expired. Please request a new one.')
            return redirect('users:settings')
        if otp_record.is_max_attempts_exceeded():
            messages.error(request, 'You have exceeded the maximum number of attempts. Please request a new code.')
            return redirect('users:settings')
        if otp_record.verify_otp(entered_otp):
            otp_record.is_verified = True
            otp_record.save(update_fields=['is_verified'])
            request.user.email = new_email
            request.user.save(update_fields=['email'])
            request.session.pop('email_change_user_id', None)
            request.session.pop('email_change_new_email', None)
            request.session.pop('email_change_otp_id', None)
            return redirect('users:email_change_success')

        otp_record.increment_attempts()
        messages.error(request, 'The verification code is incorrect. Please try again.')
        return redirect('users:verify_email_change')

    return render(request, 'users/email_change_verify.html', {'otp_record': otp_record, 'new_email': new_email})


@login_required
def resend_email_change_otp_view(request):
    new_email = request.session.get('email_change_new_email')
    if not new_email:
        messages.error(request, 'Your email change request is no longer valid.')
        return redirect('users:settings')

    otp_record, email_sent = create_email_change_otp_for_user(request.user, new_email)
    if email_sent:
        request.session['email_change_otp_id'] = otp_record.id
        messages.success(request, 'A new verification code has been sent.')
    else:
        messages.error(request, 'We could not resend the verification code. Please try again.')
    return redirect('users:verify_email_change')


@login_required
def email_change_success_view(request):
    return render(request, 'users/email_change_success.html')


WORKOUT_PLAN = {
    'monday': {
        'label': 'Monday',
        'focus': 'Chest',
        'exercises': [
            'Bench Press – 3 sets x 12 reps',
            'Incline Dumbbell Press – 3 sets x 12 reps',
            'Chest Fly – 3 sets x 12 reps',
            'Push-ups – 3 sets x max reps',
        ],
    },
    'tuesday': {
        'label': 'Tuesday',
        'focus': 'Back',
        'exercises': [
            'Lat Pulldown – 3 sets x 12 reps',
            'Seated Row – 3 sets x 12 reps',
            'Bent Over Row – 3 sets x 12 reps',
            'Deadlift (light/moderate) – 3 sets x 10 reps',
        ],
    },
    'wednesday': {
        'label': 'Wednesday',
        'focus': 'Legs',
        'exercises': [
            'Squats – 3 sets x 12 reps',
            'Leg Press – 3 sets x 12 reps',
            'Lunges – 3 sets x 12 reps each leg',
            'Leg Curl – 3 sets x 12 reps',
        ],
    },
    'thursday': {
        'label': 'Thursday',
        'focus': 'Arm Day',
        'exercises': [
            'Bicep Curl – 3 sets x 12 reps',
            'Hammer Curl – 3 sets x 12 reps',
            'Tricep Pushdown – 3 sets x 12 reps',
            'Overhead Tricep Extension – 3 sets x 12 reps',
        ],
    },
    'friday': {
        'label': 'Friday',
        'focus': 'Chest & Back',
        'exercises': [
            'Incline Press – 3 sets x 12 reps',
            'Lat Pulldown – 3 sets x 12 reps',
            'Dumbbell Press – 3 sets x 12 reps',
            'Seated Row – 3 sets x 12 reps',
        ],
    },
    'saturday': {
        'label': 'Saturday',
        'focus': 'Rest Day',
        'note': 'Active recovery only: walking, stretching, and mobility work.',
    },
    'sunday': {
        'label': 'Sunday',
        'focus': 'Cardio',
        'exercises': [
            'Running or Cycling – 20–40 minutes',
            'Jump Rope – 3 sets x 2–3 minutes',
        ],
    },
}

@login_required
def workout_view(request):
    from workouts.models import WorkoutProgram
    from django.core.paginator import Paginator

    profile = getattr(request.user, 'profile', None)
    goal = getattr(profile, 'goal', None) if profile else None

    search_query = request.GET.get('q', '').strip()
    filter_type  = request.GET.get('workout_type', '')

    qs = WorkoutProgram.objects.all()
    if search_query:
        qs = qs.filter(exercise_name__icontains=search_query)
    if filter_type:
        qs = qs.filter(workout_type=filter_type)

    paginator = Paginator(qs.order_by('day_name', 'id'), 5)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'users/workout.html', {
        'goal': goal,
        'plan': WORKOUT_PLAN,
        'page_obj': page_obj,
        'search_query': search_query,
        'filter_type': filter_type,
        'workout_types': WorkoutProgram.WORKOUT_TYPES,
    })
@login_required
def workout_day_view(request, day):
    from workouts.models import WorkoutProgram, ExerciseProgress, WorkoutCompletion

    day_key = day.lower()
    profile = getattr(request.user, 'profile', None)
    goal_raw = getattr(profile, 'goal', None) if profile else None

    goal_map = {
        'Bulking': 'bulking',
        'Maintenance': 'maintain',
        'Getting Lean': 'lose',
    }
    goal = goal_map.get(goal_raw, 'bulking')

    exercises = WorkoutProgram.objects.filter(fitness_goal=goal, day_name=day_key).order_by('id')

    if not exercises.exists():
        exercises = WorkoutProgram.objects.filter(day_name=day_key).order_by('id')

    completed_ids = set(
        ExerciseProgress.objects.filter(
            user=request.user, workout__in=exercises
        ).values_list('workout_id', flat=True)
    )

    day_completed = WorkoutCompletion.objects.filter(
        user=request.user,
        day_name=day_key,
        completed_date=timezone.localdate()
    ).exists()

    return render(request, 'users/workout_day.html', {
        'day': day_key,
        'goal': goal,
        'exercises': exercises,
        'completed_ids': completed_ids,
        'day_completed': day_completed,
    })

# ─── REST API VIEWS ───────────────────────────────────────────
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .serializers import UserProfileSerializer
from .models import UserProfile


@api_view(['GET'])
def api_user_profiles(request):
    queryset = UserProfile.objects.select_related('user').all()
    serializer = UserProfileSerializer(queryset, many=True)
    return Response(serializer.data)


@api_view(['GET'])
def api_user_profile_detail(request, pk):
    try:
        profile = UserProfile.objects.select_related('user').get(pk=pk)
    except UserProfile.DoesNotExist:
        return Response(
            {'error': 'User profile not found.'},
            status=status.HTTP_404_NOT_FOUND
        )
    serializer = UserProfileSerializer(profile)
    return Response(serializer.data)