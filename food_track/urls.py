from django.urls import path
from . import views

app_name = 'food_track'

urlpatterns = [
    path('', views.food_dashboard, name='dashboard'),
    path('nutrition-progress/', views.nutrition_progress, name='nutrition_progress'),
    path('add/', views.add_record, name='add'),
    path('save/', views.save_record, name='save'),
    path('<int:pk>/edit/', views.save_record, name='edit'),
    path('<int:pk>/delete/', views.delete_record, name='delete'),
    path('food-suggestions/', views.food_name_suggestions, name='food_suggestions'),
]