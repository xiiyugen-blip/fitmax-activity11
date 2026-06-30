from django.urls import path
from . import views

urlpatterns = [
    path("test-firebase/", views.test_firebase),
]

app_name = 'workouts'

urlpatterns = [
    path('', views.programs, name='programs'),
    path('api/<str:day>/', views.api_day, name='api_day'),
    path('progress/', views.toggle_progress, name='toggle_progress'),
    path('complete-day/', views.complete_day, name='complete_day'),
    path('<str:goal>/<str:day>/', views.day_detail, name='day_detail'),
]
