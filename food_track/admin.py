from django.contrib import admin
from .models import FoodLog
from .firebase_sync import sync_food_database_record, delete_food_database_record


@admin.register(FoodLog)
class FoodLogAdmin(admin.ModelAdmin):
    list_display = (
        'food_name',
        'calories',
        'protein',
        'carbs',
        'fats',
        'created_by',
        'date_created',
    )
    search_fields = ('food_name',)
    readonly_fields = ('firebase_id', 'date_created')
    fieldsets = (
        (None, {
            'fields': (
                'food_name',
                'calories',
                'protein',
                'carbs',
                'fats',
                'created_by',
                'firebase_id',
            )
        }),
    )

    def save_model(self, request, obj, form, change):
        if not obj.created_by:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
        try:
            sync_food_database_record(obj, user=request.user)
        except Exception as exc:
            self.message_user(request, f'Failed to sync food database: {exc}', level='error')

    def delete_model(self, request, obj):
        try:
            delete_food_database_record(obj)
        except Exception as exc:
            self.message_user(request, f'Failed to remove food item from the food database: {exc}', level='error')
        super().delete_model(request, obj)