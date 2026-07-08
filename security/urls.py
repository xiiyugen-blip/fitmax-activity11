from django.urls import path
from . import views

app_name = 'security'

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    path('forgot-password/', views.forgot_password_view, name='forgot_password'),
    path('verify-otp/', views.verify_otp_view, name='verify_otp'),
    path('verify-login-otp/', views.verify_login_otp_view, name='verify_login_otp'),
    path('resend-otp/', views.resend_otp_view, name='resend_otp'),
    path('create-new-password/', views.create_new_password_view, name='create_new_password'),
    path('password-reset-success/', views.password_reset_success_view, name='password_reset_success'),
]