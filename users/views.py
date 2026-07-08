import json

from django.conf import settings
from django.shortcuts import render, redirect
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash, get_user_model
from django import forms
from django.db.models import Sum, Q
from django.utils import timezone
from django.core.paginator import Paginator
from .models import Profile, UserProfile
from .forms import (
    OnboardingForm,
    ProfileEditForm,
    ProfilePictureForm,
    EmailChangeForm,
    WorkoutPreferencesForm,
    WorkoutScheduleForm,
    WorkoutLocationForm,
    AdminUserEditForm,
)
from .utils import optimize_profile_image_upload
from .firebase_sync import sync_user_to_firestore
from .workout_cycle import get_workout_types_for_day, get_all_day_labels, get_label_for_day
from food_track.models import FoodRecord
from security.models import EmailChangeOTP
from security.utils import create_email_change_otp_for_user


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


def _filter_workouts_by_environment(queryset, environment):
    if environment == 'gym':
        return queryset.filter(environment__in=['gym', 'both'])
    if environment == 'home':
        return queryset.filter(environment__in=['home', 'both'])
    return queryset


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
            profile.update_recommendation()
            profile.save()
            sync_user_to_firestore(request.user, user_profile=profile, request=request)
            return redirect('users:onboarding_preferences')
    else:
        form = OnboardingForm(instance=profile)

    return render(request, 'users/onboarding.html', {'form': form})


@login_required
def onboarding_preferences_view(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        form = WorkoutPreferencesForm(request.POST)
        if form.is_valid():
            profile.workout_location = form.cleaned_data['workout_location']
            profile.workout_days = form.cleaned_data['workout_days']
            profile.is_completed = True
            profile.save(update_fields=['workout_location', 'workout_days', 'is_completed'])
            sync_user_to_firestore(request.user, user_profile=profile, request=request)
            return redirect('users:onboarding_finish')
    else:
        form = WorkoutPreferencesForm(initial={
            'workout_location': profile.workout_location,
            'workout_days': profile.workout_days or [],
        })

    return render(request, 'users/onboarding_preferences.html', {'form': form})


@login_required
def onboarding_finish_view(request):
    profile = getattr(request.user, 'user_profile', None)
    if not profile or not profile.is_completed:
        return redirect('users:onboarding_preferences')

    return render(request, 'users/onboarding_finish.html')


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
            sync_user_to_firestore(request.user, user_profile=profile, request=request)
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
    firestore_profile = None
    display_name = ''
    display_profile_image = ''

    try:
        profile = request.user.profile
        exercise_profile = None
        try:
            from .firebase_sync import get_user_firestore_profile
            firestore_profile = get_user_firestore_profile(request.user) or {}
        except Exception:
            firestore_profile = {}

        if firestore_profile:
            workout_days_value = firestore_profile.get('selectedWorkoutDays') or []
            if isinstance(workout_days_value, (list, tuple, set)):
                workout_days = len(workout_days_value)
            elif workout_days_value:
                workout_days = 1
            display_name = firestore_profile.get('fullName') or request.user.get_full_name() or request.user.username
            display_profile_image = firestore_profile.get('profileImage') or ''
        else:
            workout_days = getattr(profile, 'workout_days', 3)
            display_name = request.user.get_full_name() or request.user.username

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
            'firestore_profile': firestore_profile,
            'display_name': display_name,
            'display_profile_image': display_profile_image,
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
def admin_settings_view(request):
    if not request.user.is_staff and not request.user.is_superuser:
        return render(request, 'users/admin_access_denied.html', {'user': request.user})

    User = get_user_model()
    users_qs = User.objects.select_related('user_profile').all()

    search_query = request.GET.get('q', '').strip()
    role_filter = request.GET.get('role', '').strip()
    location_filter = request.GET.get('location', '').strip()
    goal_filter = request.GET.get('goal', '').strip()
    status_filter = request.GET.get('status', '').strip()
    sort_by = request.GET.get('sort', 'newest')

    if search_query:
        users_qs = users_qs.filter(
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(username__icontains=search_query) |
            Q(email__icontains=search_query)
        )
    if role_filter:
        if role_filter == 'admin':
            users_qs = users_qs.filter(Q(is_staff=True) | Q(is_superuser=True))
        else:
            users_qs = users_qs.filter(is_staff=False, is_superuser=False)
    if location_filter:
        users_qs = users_qs.filter(user_profile__workout_location=location_filter)
    if goal_filter:
        users_qs = users_qs.filter(user_profile__fitness_goal=goal_filter)
    if status_filter:
        users_qs = users_qs.filter(is_active=status_filter == 'active')

    if sort_by == 'oldest':
        users_qs = users_qs.order_by('date_joined', 'username')
    elif sort_by == 'name_asc':
        users_qs = users_qs.order_by('first_name', 'last_name', 'username')
    elif sort_by == 'name_desc':
        users_qs = users_qs.order_by('-first_name', '-last_name', 'username')
    else:
        users_qs = users_qs.order_by('-date_joined', '-id')

    total_users = User.objects.count()
    active_users = User.objects.filter(is_active=True).count()
    inactive_users = User.objects.filter(is_active=False).count()
    admin_users = User.objects.filter(Q(is_staff=True) | Q(is_superuser=True)).count()

    paginator = Paginator(users_qs, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    selected_user_id = request.GET.get('view_user_id') or request.GET.get('edit_user_id')
    selected_user = None
    selected_profile = None
    selected_workout_profile = None
    edit_form = None
    workout_progress_count = 0
    completed_workout_days = 0
    if selected_user_id:
        selected_user = User.objects.select_related('user_profile').filter(id=selected_user_id).first()
        if selected_user:
            selected_profile = getattr(selected_user, 'user_profile', None)
            try:
                selected_workout_profile = selected_user.profile
            except Exception:
                selected_workout_profile = None
            if selected_user.id:
                from workouts.models import ExerciseProgress, WorkoutCompletion
                workout_progress_count = ExerciseProgress.objects.filter(user=selected_user).count()
                completed_workout_days = WorkoutCompletion.objects.filter(user=selected_user).count()
            if request.method == 'POST' and request.POST.get('action') == 'edit_user' and str(selected_user.id) == request.POST.get('user_id'):
                edit_form = AdminUserEditForm(request.POST, user=selected_user)
                if edit_form.is_valid():
                    selected_user.first_name = edit_form.cleaned_data['first_name'].strip()
                    selected_user.last_name = edit_form.cleaned_data['last_name'].strip()
                    selected_user.username = edit_form.cleaned_data['username'].strip()
                    selected_user.email = edit_form.cleaned_data['email'].strip()
                    selected_user.is_staff = bool(edit_form.cleaned_data['is_staff'])
                    selected_user.save(update_fields=['first_name', 'last_name', 'username', 'email', 'is_staff'])

                    if selected_profile is None:
                        selected_profile, _ = UserProfile.objects.get_or_create(user=selected_user)
                    selected_profile.age = edit_form.cleaned_data['age']
                    selected_profile.gender = edit_form.cleaned_data['gender']
                    selected_profile.height_cm = edit_form.cleaned_data['height_cm']
                    selected_profile.weight_kg = edit_form.cleaned_data['weight_kg']
                    selected_profile.fitness_goal = edit_form.cleaned_data['fitness_goal']
                    selected_profile.workout_location = edit_form.cleaned_data['workout_location']
                    selected_profile.save()
                    messages.success(request, f'User {selected_user.username} updated successfully.')
                    return redirect('users:admin_settings')
            elif request.method == 'POST' and request.POST.get('action') == 'edit_user':
                edit_form = AdminUserEditForm(request.POST, user=selected_user)
            else:
                edit_form = AdminUserEditForm(initial={
                    'first_name': selected_user.first_name,
                    'last_name': selected_user.last_name,
                    'username': selected_user.username,
                    'email': selected_user.email,
                    'is_staff': selected_user.is_staff or selected_user.is_superuser,
                    'age': selected_profile.age if selected_profile else None,
                    'gender': selected_profile.gender if selected_profile else '',
                    'height_cm': selected_profile.height_cm if selected_profile else None,
                    'weight_kg': selected_profile.weight_kg if selected_profile else None,
                    'fitness_goal': selected_profile.fitness_goal if selected_profile else '',
                    'workout_location': selected_profile.workout_location if selected_profile else '',
                }, user=selected_user)

    def _build_redirect_query(source):
        query_parts = []
        for key in ['q', 'role', 'location', 'goal', 'status', 'sort', 'page']:
            value = source.get(key, '')
            if value:
                query_parts.append(f'{key}={value}')
        return '&'.join(query_parts)

    if request.method == 'POST' and request.POST.get('action') == 'delete_selected':
        selected_ids = [user_id.strip() for user_id in request.POST.getlist('selected_user_ids') if user_id and user_id.strip().isdigit()]
        if not selected_ids:
            messages.error(request, 'Please select at least one user to delete.')
        else:
            deleted_count = 0
            for user_id in selected_ids:
                if user_id == str(request.user.id):
                    continue
                target_user = User.objects.filter(id=int(user_id)).first()
                if target_user:
                    target_user.delete()
                    deleted_count += 1
            if deleted_count:
                messages.success(request, f'{deleted_count} user(s) deleted successfully.')
            else:
                messages.error(request, 'No users were deleted. You cannot delete your own account from this selection.')
        query_string = _build_redirect_query(request.POST)
        return redirect(f"{reverse('users:admin_settings')}?{query_string}" if query_string else reverse('users:admin_settings'))

    if request.method == 'POST' and request.POST.get('action') == 'delete_user':
        target_user = User.objects.filter(id=request.POST.get('user_id')).first()
        if not target_user:
            messages.error(request, 'The selected user no longer exists.')
        elif target_user.id == request.user.id:
            messages.error(request, 'You cannot delete your own account.')
        else:
            username = target_user.username
            target_user.delete()
            messages.success(request, f'User {username} was deleted successfully.')
        query_string = _build_redirect_query(request.POST)
        return redirect(f"{reverse('users:admin_settings')}?{query_string}" if query_string else reverse('users:admin_settings'))

    context = {
        'page_obj': page_obj,
        'users': page_obj.object_list,
        'search_query': search_query,
        'role_filter': role_filter,
        'location_filter': location_filter,
        'goal_filter': goal_filter,
        'status_filter': status_filter,
        'sort_by': sort_by,
        'selected_user': selected_user,
        'selected_profile': selected_profile,
        'selected_workout_profile': selected_workout_profile,
        'workout_progress_count': workout_progress_count,
        'completed_workout_days': completed_workout_days,
        'total_users': total_users,
        'active_users': active_users,
        'inactive_users': inactive_users,
        'admin_users': admin_users,
        'edit_form': edit_form,
        'show_view_modal': bool(request.GET.get('view_user_id')),
        'show_edit_modal': bool(request.GET.get('edit_user_id')),
        'goal_choices': UserProfile.FITNESS_GOAL_CHOICES,
        'location_choices': UserProfile.WORKOUT_LOCATION_CHOICES,
        'role_choices': [('admin', 'Admin'), ('user', 'User')],
    }
    return render(request, 'users/admin_settings.html', context)


@login_required
def settings_view(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)

    password_form = PasswordChangeForm(user=request.user)
    goal_form = GoalForm(initial={'goal': getattr(profile, 'goal', None)})
    email_form = EmailChangeForm(user_id=request.user.id)
    location_form = WorkoutLocationForm(instance=user_profile)
    profile_picture_form = ProfilePictureForm(request.POST or None, request.FILES or None)
    schedule_form = WorkoutScheduleForm(initial={'workout_days': user_profile.workout_days or []})

    if request.method == 'POST':
        if request.POST.get('form_type') == 'password':
            password_form = PasswordChangeForm(user=request.user, data=request.POST)
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)
                messages.success(request, 'Your password has been updated successfully.')
                return redirect('users:settings')
        elif request.POST.get('form_type') == 'profile_picture':
            profile_picture_form = ProfilePictureForm(request.POST, request.FILES)
            if profile_picture_form.is_valid():
                if profile_picture_form.cleaned_data.get('remove_picture'):
                    if user_profile.profile_picture:
                        user_profile.profile_picture.delete(save=False)
                    user_profile.profile_picture = None
                elif profile_picture_form.cleaned_data.get('profile_picture'):
                    optimized_file = optimize_profile_image_upload(profile_picture_form.cleaned_data['profile_picture'])
                    user_profile.profile_picture.save(
                        profile_picture_form.cleaned_data['profile_picture'].name,
                        optimized_file,
                        save=False,
                    )
                user_profile.save(update_fields=['profile_picture'])
                sync_user_to_firestore(request.user, user_profile=user_profile, request=request)
                messages.success(request, 'Your profile picture has been updated successfully.')
                return redirect('users:settings')
        elif request.POST.get('form_type') == 'goal':
            goal_form = GoalForm(request.POST)
            if goal_form.is_valid():
                profile.goal = goal_form.cleaned_data['goal']
                profile.set_plan(make_workout_plan(profile.goal, getattr(profile, 'workout_days', 3)))
                profile.save()
                sync_user_to_firestore(request.user, user_profile=user_profile, request=request)
                messages.success(request, 'Your goal has been updated successfully.')
                return redirect('users:settings')
        elif request.POST.get('form_type') == 'location':
            location_form = WorkoutLocationForm(request.POST, instance=user_profile)
            if location_form.is_valid():
                location_form.save()
                sync_user_to_firestore(request.user, user_profile=user_profile, request=request)
                messages.success(request, 'Your workout location has been updated successfully.')
                return redirect('users:settings')
        elif request.POST.get('form_type') == 'workout_schedule':
            schedule_form = WorkoutScheduleForm(request.POST)
            if schedule_form.is_valid():
                user_profile.workout_days = list(schedule_form.cleaned_data['workout_days'])
                user_profile.save(update_fields=['workout_days'])
                sync_user_to_firestore(request.user, user_profile=user_profile, request=request)
                messages.success(request, 'Workout schedule updated successfully!')
                return redirect('users:settings')
            messages.error(request, 'Please select at least one workout day.')
        elif request.POST.get('form_type') == 'login_otp':
            user_profile.require_login_otp = bool(request.POST.get('enable_login_otp'))
            user_profile.save(update_fields=['require_login_otp'])
            messages.success(request, 'Your login security setting has been updated.')
            return redirect('users:settings')

    return render(
        request,
        'users/settings.html',
        {
            'profile': profile,
            'user_profile': user_profile,
            'password_form': password_form,
            'goal_form': goal_form,
            'location_form': location_form,
            'schedule_form': schedule_form,
            'email_form': email_form,
            'profile_picture_form': profile_picture_form,
            'workout_schedule_days': [day for day, _ in UserProfile.WORKOUT_DAYS_CHOICES],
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


@login_required
def workout_view(request):
    from workouts.models import WorkoutProgram
    from django.core.paginator import Paginator

    profile = getattr(request.user, 'profile', None)
    goal = getattr(profile, 'goal', None) if profile else None

    user_profile = getattr(request.user, 'user_profile', None)
    day_labels = get_all_day_labels(user_profile)

    search_query = request.GET.get('q', '').strip()
    filter_type  = request.GET.get('workout_type', '')

    qs = WorkoutProgram.objects.all()
    if search_query:
        qs = qs.filter(exercise_name__icontains=search_query)
    if filter_type:
        qs = qs.filter(workout_type=filter_type)

    qs = _filter_workouts_by_environment(qs, _get_user_workout_environment(request))

    paginator = Paginator(qs.order_by('day_name', 'id'), 5)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'users/workout.html', {
        'goal': goal,
        'day_labels': day_labels,
        'page_obj': page_obj,
        'search_query': search_query,
        'filter_type': filter_type,
        'workout_types': WorkoutProgram.WORKOUT_TYPES,
    })


@login_required
def workout_day_view(request, day):
    from workouts.models import WorkoutProgram, ExerciseProgress, WorkoutCompletion

    day_key = day.lower()
    day_title = day_key.title()

    profile = getattr(request.user, 'profile', None)
    goal_raw = getattr(profile, 'goal', None) if profile else None

    goal_map = {
        'Bulking': 'bulking',
        'Maintenance': 'maintain',
        'Getting Lean': 'lose',
    }
    goal = goal_map.get(goal_raw, 'bulking')

    user_profile = getattr(request.user, 'user_profile', None)
    workout_types = get_workout_types_for_day(user_profile, day_title)
    slot_label = get_label_for_day(user_profile, day_title)

    if workout_types is None:
        # This weekday isn't one of the user's picked workout days.
        return render(request, 'users/workout_day.html', {
            'day': day_key,
            'slot_label': slot_label,
            'goal': goal,
            'exercises': [],
            'completed_ids': set(),
            'day_completed': False,
            'not_scheduled': True,
        })

    exercises = WorkoutProgram.objects.filter(fitness_goal=goal, workout_type__in=workout_types)
    exercises = _filter_workouts_by_environment(exercises, _get_user_workout_environment(request))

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
        'slot_label': slot_label,
        'goal': goal,
        'exercises': exercises,
        'completed_ids': completed_ids,
        'day_completed': day_completed,
        'not_scheduled': False,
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