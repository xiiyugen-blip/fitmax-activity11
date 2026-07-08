from django.urls import path
from .import views 

app_name = 'users'

urlpatterns = [
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('setup/', views.setup_goal, name='setup'),
    path('onboarding/', views.onboarding_view, name='onboarding'),
    path('onboarding/preferences/', views.onboarding_preferences_view, name='onboarding_preferences'),
    path('onboarding/finish/', views.onboarding_finish_view, name='onboarding_finish'),
    path('profile/', views.profile_view, name='profile'),
    path('profile/edit/', views.profile_view, name='profile_edit'),
    path('settings/', views.settings_view, name='settings'),
    path('admin-settings/', views.admin_settings_view, name='admin_settings'),
    path('settings/email-change/', views.start_email_change_view, name='email_change_start'),
    path('settings/email-change/verify/', views.verify_email_change_view, name='verify_email_change'),
    path('settings/email-change/resend/', views.resend_email_change_otp_view, name='resend_email_change_otp'),
    path('settings/email-change/success/', views.email_change_success_view, name='email_change_success'),
    path('workout/', views.workout_view, name='workout'),
    path('workout/<str:day>/', views.workout_day_view, name='workout_day'),
]