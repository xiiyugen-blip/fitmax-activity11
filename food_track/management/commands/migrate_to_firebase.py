from django.core.management.base import BaseCommand

from firebase_config import db
from food_track.models import FoodLog, FoodRecord


class Command(BaseCommand):
    help = 'Migrate existing food records from Django into Firebase Firestore'

    def handle(self, *args, **options):
        migrated = []

        for obj in FoodLog.objects.order_by('id'):
            doc_id = obj.firebase_id or str(obj.pk)
            payload = {
                'id': doc_id,
                'food_name': obj.food_name or '',
                'food_name_lower': (obj.food_name or '').strip().lower(),
                'calories': obj.calories or 0,
                'protein': obj.protein or 0,
                'carbs': obj.carbs or 0,
                'fats': obj.fats or 0,
                'date_created': obj.date_created.isoformat() if obj.date_created else None,
                'created_by_id': obj.created_by.id if obj.created_by else None,
                'created_by_name': getattr(obj.created_by, 'username', None),
            }
            db.collection('food_database').document(doc_id).set(payload)
            if not obj.firebase_id:
                obj.firebase_id = doc_id
                obj.save(update_fields=['firebase_id'])
            migrated.append(("food_database", doc_id, obj.food_name))

        for obj in FoodRecord.objects.order_by('id'):
            doc_id = f"foodrecord_{obj.pk}"
            payload = {
                'id': doc_id,
                'source_model': 'FoodRecord',
                'name': obj.name or '',
                'calories': obj.calories or 0,
                'amount': obj.amount or '',
                'weight_grams': obj.weight_grams,
                'protein_estimated': obj.protein_estimated,
                'created_at': obj.created_at.isoformat() if obj.created_at else None,
                'user_id': obj.user_id,
            }
            db.collection('food_records').document(doc_id).set(payload)
            migrated.append(("food_records", doc_id, obj.name))

        self.stdout.write(
            self.style.SUCCESS(
                f'Migrated {len(migrated)} records to Firebase Firestore.'
            )
        )
        for collection, doc_id, name in migrated:
            self.stdout.write(f'- {collection}: {doc_id} ({name})')
