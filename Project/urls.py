from django.contrib import admin
from django.urls import path, include
from django.shortcuts import redirect
from django.conf import settings
from django.conf.urls.static import static
from workouts import views as workouts_views
from users import views as users_views

urlpatterns = [
    # HOME → redirect to login page
    path('', lambda request: redirect('security:login')),

    # APPS
    path('security/', include('security.urls')),
    path('users/', include('users.urls')),
    path('food/', include('food_track.urls')),
    path('workouts/', include('workouts.urls')),
    path('workout/<str:day>/', workouts_views.programs),

    # ADMIN
    path('admin/', admin.site.urls),

    # CAPTCHA   
    path('captcha/', include('captcha.urls')),

    # ── REST API ENDPOINTS ──────────────────────────────────────
    path('api/workouts/',           workouts_views.api_workout_programs,      name='api-workouts'),
    path('api/workouts/<int:pk>/',  workouts_views.api_workout_program_detail, name='api-workout-detail'),
    path('api/progress/',           workouts_views.api_exercise_progress,     name='api-progress'),
    path('api/completions/',        workouts_views.api_workout_completions,   name='api-completions'),
    path('api/members/',            users_views.api_user_profiles,            name='api-members'),
    path('api/members/<int:pk>/',   users_views.api_user_profile_detail,      name='api-member-detail'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)