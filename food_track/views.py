import json
from datetime import timedelta

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone

from .models import FoodLog, FoodRecord
from django.db.models import Sum


def get_calorie_target(goal):
	if goal == 'Bulking':
		return 3000
	if goal == 'Maintenance':
		return 2200
	if goal == 'Getting Lean':
		return 1800
	return 2200


@login_required
def food_dashboard(request):
	records = FoodRecord.objects.filter(user=request.user).order_by('-created_at')
	
	today = timezone.localdate()

	calories_today = records.filter(
	    created_at__date=today
	).aggregate(total=Sum('calories'))['total'] or 0

	
	query = request.GET.get('q')

	if query:
		records = records.filter(name__icontains=query)
		
	
	



	
	profile = getattr(request.user, 'profile', None)
	user_goal = getattr(profile, 'goal', None) if profile else None
	calories_target = get_calorie_target(user_goal)
	calories_remaining = calories_target - calories_today

	return render(request, 'food_track/foodtrack.html', {
		'records': records,
		'calories_today': calories_today,
		'calories_remaining': calories_remaining,
		'calories_target': calories_target,
		'user_goal': user_goal,
        'firebase_config_json': json.dumps(getattr(settings, 'FIREBASE_CONFIG', {})),
        'firebase_user_id': request.user.id,
        'firebase_current_date': today.isoformat(),
	})


def get_calorie_target_for_user(profile=None, user_profile=None):
    base_target = get_calorie_target(getattr(profile, 'goal', None))
    if user_profile:
        if user_profile.fitness_goal == 'Lose Weight':
            return max(1600, base_target - 200 if (user_profile.bmi and user_profile.bmi >= 25) else base_target - 100)
        if user_profile.fitness_goal == 'Build Muscle':
            return max(2400, base_target + 200)
        if user_profile.fitness_goal == 'Gain Weight':
            return max(2600, base_target + 300)
        if user_profile.fitness_goal == 'Improve Fitness':
            return max(2000, base_target)
    return base_target


@login_required
def nutrition_progress(request):
    today = timezone.localdate()
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)

    profile = getattr(request.user, 'profile', None)
    user_profile = getattr(request.user, 'user_profile', None)
    calorie_target = get_calorie_target_for_user(profile, user_profile)

    protein_target = max(120, round((getattr(user_profile, 'weight_kg', None) or 70) * 1.6))

    day_data = {}
    for offset in range(7):
        current_day = week_start + timedelta(days=offset)
        day_data[current_day] = {
            'calories': 0,
            'protein': 0,
            'carbs': 0,
            'fats': 0,
            'meals': 0,
        }

    food_records = FoodRecord.objects.filter(
        user=request.user,
        created_at__date__gte=week_start,
        created_at__date__lte=week_end,
    ).order_by('created_at')

    for record in food_records:
        day_key = record.created_at.date()
        if day_key not in day_data:
            continue
        protein_value = record.protein_estimated or 0
        carbs_value, fats_value = estimate_macros(record.calories, protein_value)
        day_data[day_key]['calories'] += record.calories
        day_data[day_key]['protein'] += protein_value
        day_data[day_key]['carbs'] += carbs_value
        day_data[day_key]['fats'] += fats_value
        day_data[day_key]['meals'] += 1

    food_logs = FoodLog.objects.filter(
        created_by=request.user,
        date_created__date__gte=week_start,
        date_created__date__lte=week_end,
    ).order_by('date_created')

    for food_log in food_logs:
        day_key = food_log.date_created.date()
        if day_key not in day_data:
            continue
        day_data[day_key]['calories'] += food_log.calories or 0
        day_data[day_key]['protein'] += food_log.protein or 0
        day_data[day_key]['carbs'] += food_log.carbs or 0
        day_data[day_key]['fats'] += food_log.fats or 0
        day_data[day_key]['meals'] += 1

    daily_summary = []
    achieved_days = 0
    total_calories = 0
    total_protein = 0
    total_meals = 0
    total_score = 0
    best_day = None
    worst_day = None

    for offset in range(7):
        current_day = week_start + timedelta(days=offset)
        values = day_data[current_day]
        ratio = values['calories'] / calorie_target if calorie_target else 0
        if values['calories'] >= calorie_target * 0.95 and values['calories'] <= calorie_target * 1.05:
            status = 'Excellent'
            score = 96
        elif values['calories'] >= calorie_target * 0.8 and values['calories'] <= calorie_target * 1.2:
            status = 'Good'
            score = 84
        elif values['calories'] >= calorie_target * 0.6 and values['calories'] <= calorie_target * 1.4:
            status = 'Needs Improvement'
            score = 68
        else:
            status = 'Poor'
            score = max(40, round(100 - abs(values['calories'] - calorie_target) / max(1, calorie_target) * 100))

        if status in {'Excellent', 'Good'}:
            achieved_days += 1

        if ratio <= 0.95:
            score = max(score, round(100 - (calorie_target - values['calories']) / max(1, calorie_target) * 100))
        elif ratio >= 1.05:
            score = min(score, round(100 - (values['calories'] - calorie_target) / max(1, calorie_target) * 100))

        score = max(0, min(100, score))
        total_score += score
        total_calories += values['calories']
        total_protein += values['protein']
        total_meals += values['meals']
        progress_percent = min(100, round(values['calories'] / calorie_target * 100)) if calorie_target else 0

        calories_bar_height = max(20, min(180, round((values['calories'] / max(1, calorie_target)) * 140)))
        protein_bar_height = max(20, min(180, round((values['protein'] / max(1, protein_target)) * 140)))
        goal_bar_height = 140

        day_record = {
            'date': current_day,
            'label': current_day.strftime('%a'),
            'full_label': current_day.strftime('%A'),
            'calories': values['calories'],
            'protein': round(values['protein'], 1),
            'carbs': round(values['carbs'], 1),
            'fats': round(values['fats'], 1),
            'meals': values['meals'],
            'target': calorie_target,
            'status': status,
            'score': score,
            'progress_percent': progress_percent,
            'calories_bar_height': calories_bar_height,
            'protein_bar_height': protein_bar_height,
            'goal_bar_height': goal_bar_height,
        }
        daily_summary.append(day_record)

        if best_day is None or score > best_day['score']:
            best_day = day_record
        if worst_day is None or score < worst_day['score']:
            worst_day = day_record

    average_calories = round(total_calories / 7) if total_calories else 0
    average_protein = round(total_protein / 7, 1) if total_protein else 0
    weekly_score = round(total_score / 7) if daily_summary else 0

    if achieved_days >= 5:
        recommendation = 'Your nutrition has been consistent this week. Keep your protein intake steady and stay mindful of weekend snacking.'
    elif average_protein < protein_target:
        recommendation = 'Your protein intake was consistently below your recommended target. Try adding lean protein to each meal.'
    elif average_calories > calorie_target:
        recommendation = 'Your average calories are trending above your target. Reduce high-calorie snacks and keep portions balanced.'
    else:
        recommendation = 'Your eating habits are improving. Continue building balanced meals and keeping hydration in check.'

    return render(request, 'food_track/nutrition_progress.html', {
        'daily_summary': daily_summary,
        'week_start': week_start,
        'week_end': week_end,
        'calorie_target': calorie_target,
        'protein_target': protein_target,
        'weekly_score': weekly_score,
        'goal_achieved': achieved_days,
        'average_calories': average_calories,
        'average_protein': average_protein,
        'best_day': best_day,
        'worst_day': worst_day,
        'total_calories': total_calories,
        'total_meals': total_meals,
        'recommendation': recommendation,
    })


def estimate_macros(calories, protein_estimated):
    protein_value = float(protein_estimated or 0)
    protein_calories = protein_value * 4
    remaining_calories = max(0, calories - protein_calories)
    carbs = round((remaining_calories * 0.6) / 4, 1) if calories else 0
    fats = round((remaining_calories * 0.4) / 9, 1) if calories else 0
    return carbs, fats


@login_required
def add_record(request):
	if request.method == 'POST':
		name = (request.POST.get('name') or '').strip()
		calories = request.POST.get('calories') or 0
		amount = request.POST.get('amount', '')
		weight = request.POST.get('weight_grams')

		if not name:
			return redirect('food_track:dashboard')

		try:
			calories = int(calories)
			if calories < 0:
				calories = 0
		except (ValueError, TypeError):
			calories = 0

		try:
			weight_val = int(weight) if weight else None
			if weight_val is not None and weight_val < 0:
				weight_val = None
		except (ValueError, TypeError):
			weight_val = None

		protein_lookup = {
			'chicken': 31.0,
			'chicken breast': 31.0,
			'egg': 13.0,
			'beef': 26.0,
			'salmon': 20.0,
			'tofu': 8.0,
			'lentil': 9.0,
			'beans': 9.0,
			'rice': 2.7,
			'milk': 3.4,
			'cheese': 25.0,
			'yogurt': 10.0,
		}

		name_l = name.lower()
		matched_pp100 = None
		for key, val in protein_lookup.items():
			if key in name_l:
				matched_pp100 = val
				break

		protein_est = None
		if weight_val:
			pp100 = matched_pp100 if matched_pp100 is not None else 10.0
			protein_est = round(weight_val * (pp100 / 100.0), 1)
		elif calories and calories > 0:
			protein_est = round((calories * 0.20) / 4.0, 1)

		FoodRecord.objects.create(
			user=request.user,
			name=name,
			calories=calories,
			amount=amount,
			weight_grams=weight_val,
			protein_estimated=protein_est,
		)

	return redirect('food_track:dashboard')


@login_required
def save_record(request, pk=None):
	record = None
	if pk is not None:
		record = get_object_or_404(FoodRecord, pk=pk, user=request.user)

	if request.method == 'POST':
		name = (request.POST.get('name') or '').strip()
		calories = request.POST.get('calories') or 0
		amount = request.POST.get('amount', '')
		weight = request.POST.get('weight_grams')

		if not name:
			if request.headers.get('x-requested-with') == 'XMLHttpRequest':
				return JsonResponse({'status': 'error', 'message': 'Food name required.'}, status=400)
			return redirect('food_track:dashboard')

		try:
			calories = int(calories)
			if calories < 0:
				calories = 0
		except (ValueError, TypeError):
			calories = 0

		try:
			weight_val = int(weight) if weight else None
			if weight_val is not None and weight_val < 0:
				weight_val = None
		except (ValueError, TypeError):
			weight_val = None

		protein_lookup = {
			'chicken': 31.0,
			'chicken breast': 31.0,
			'egg': 13.0,
			'beef': 26.0,
			'salmon': 20.0,
			'tofu': 8.0,
			'lentil': 9.0,
			'beans': 9.0,
			'rice': 2.7,
			'milk': 3.4,
			'cheese': 25.0,
			'yogurt': 10.0,
		}

		name_l = name.lower()
		matched_pp100 = None
		for key, val in protein_lookup.items():
			if key in name_l:
				matched_pp100 = val
				break

		protein_est = None
		if weight_val:
			pp100 = matched_pp100 if matched_pp100 is not None else 10.0
			protein_est = round(weight_val * (pp100 / 100.0), 1)
		elif calories and calories > 0:
			protein_est = round((calories * 0.20) / 4.0, 1)

		if record is None:
			record = FoodRecord.objects.create(
				user=request.user,
				name=name,
				calories=calories,
				amount=amount,
				weight_grams=weight_val,
				protein_estimated=protein_est,
			)
		else:
			record.name = name
			record.calories = calories
			record.amount = amount
			record.weight_grams = weight_val
			record.protein_estimated = protein_est
			record.save()

		if request.headers.get('x-requested-with') == 'XMLHttpRequest':
			return JsonResponse({
				'status': 'ok',
				'record': {
					'pk': record.pk,
					'name': record.name,
					'calories': record.calories,
					'amount': record.amount,
					'weight_grams': record.weight_grams,
					'protein_estimated': record.protein_estimated,
				}
			})

		return redirect('food_track:dashboard')

	return redirect('food_track:dashboard')


@login_required
def delete_record(request, pk):
	record = get_object_or_404(FoodRecord, pk=pk, user=request.user)
	if request.method == 'POST':
		record.delete()
	return redirect('food_track:dashboard')
