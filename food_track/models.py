from django.db import models
from django.conf import settings
from django.utils import timezone


class FoodRecord(models.Model):
	user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
	name = models.CharField(max_length=200)
	calories = models.PositiveIntegerField()
	amount = models.CharField(max_length=100, blank=True)  # e.g. '1 cup', '2 slices'
	weight_grams = models.PositiveIntegerField(null=True, blank=True)
	protein_estimated = models.FloatField(null=True, blank=True)


	created_at = models.DateTimeField(auto_now_add=True)

	def __str__(self):
		return f"{self.name} ({self.calories} kcal)"

class FoodLog(models.Model):
    food_name = models.CharField(max_length=100)
    calories = models.IntegerField()
    protein = models.FloatField(default=0)
    carbs = models.FloatField(default=0)
    fats = models.FloatField(default=0)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='created_food_database_items'
    )
    firebase_id = models.CharField(max_length=128, blank=True)
    date_created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.food_name} ({self.calories} kcal)"
