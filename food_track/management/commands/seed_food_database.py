from django.core.management.base import BaseCommand
from food_track.models import FoodLog
from food_track.firebase_sync import sync_food_database_record


FOODS = [
    # (name, calories, protein_g, carbs_g, fats_g) -- estimates per typical serving

    # ===== Basic / generic (from before) =====
    ("Chicken Breast (100g, cooked)", 165, 31.0, 0, 3.6),
    ("White Rice (1 cup, cooked)", 205, 4.3, 45.0, 0.4),
    ("Brown Rice (1 cup, cooked)", 216, 5.0, 45.0, 1.8),
    ("Egg (1 large)", 70, 6.3, 0.6, 5.0),
    ("Egg White (1 large)", 17, 3.6, 0.2, 0.1),
    ("Beef, lean ground (100g)", 250, 26.0, 0, 15.0),
    ("Salmon (100g, cooked)", 208, 20.0, 0, 13.0),
    ("Tuna (100g, canned in water)", 116, 26.0, 0, 1.0),
    ("Tofu (100g, firm)", 144, 15.0, 3.0, 8.0),
    ("Milk, whole (1 cup)", 149, 7.7, 12.0, 8.0),
    ("Milk, skim (1 cup)", 83, 8.3, 12.0, 0.2),
    ("Greek Yogurt, plain (170g)", 100, 17.0, 6.0, 0.7),
    ("Cheddar Cheese (1 slice)", 113, 7.0, 0.4, 9.0),
    ("Banana (1 medium)", 105, 1.3, 27.0, 0.4),
    ("Apple (1 medium)", 95, 0.5, 25.0, 0.3),
    ("Oats, rolled (1 cup dry)", 307, 11.0, 55.0, 5.0),
    ("Peanut Butter (2 tbsp)", 190, 8.0, 6.0, 16.0),
    ("Almonds (28g / 1oz)", 164, 6.0, 6.0, 14.0),
    ("Bread, whole wheat (1 slice)", 81, 4.0, 14.0, 1.1),
    ("Sweet Potato (1 medium, baked)", 103, 2.3, 24.0, 0.2),
    ("Broccoli (1 cup, cooked)", 55, 3.7, 11.0, 0.6),
    ("Avocado (1 medium)", 240, 3.0, 12.0, 22.0),
    ("Pork Chop (100g, cooked)", 231, 25.0, 0, 14.0),
    ("Shrimp (100g, cooked)", 99, 24.0, 0.2, 0.3),
    ("Lentils (1 cup, cooked)", 230, 18.0, 40.0, 0.8),
    ("Black Beans (1 cup, cooked)", 227, 15.0, 41.0, 0.9),
    ("Quinoa (1 cup, cooked)", 222, 8.1, 39.0, 3.6),
    ("Protein Shake (1 scoop whey)", 120, 24.0, 3.0, 1.5),
    ("Pasta (1 cup, cooked)", 220, 8.0, 43.0, 1.3),
    ("Pizza (1 slice, cheese)", 285, 12.0, 36.0, 10.0),

    # ===== Ulam / Main dishes =====
    ("Adobo, chicken (1 cup w/ sauce)", 320, 28.0, 6.0, 20.0),
    ("Adobo, pork (1 cup w/ sauce)", 400, 24.0, 6.0, 30.0),
    ("Sinigang na baboy (1 bowl)", 280, 20.0, 12.0, 17.0),
    ("Sinigang na hipon (1 bowl)", 180, 18.0, 10.0, 6.0),
    ("Sinigang na bangus (1 bowl)", 220, 20.0, 10.0, 10.0),
    ("Kare-Kare (1 cup)", 450, 22.0, 18.0, 32.0),
    ("Menudo (1 cup)", 320, 20.0, 18.0, 18.0),
    ("Afritada (1 cup)", 300, 20.0, 15.0, 17.0),
    ("Caldereta, beef (1 cup)", 420, 25.0, 15.0, 28.0),
    ("Caldereta, goat (kaldereta kambing, 1 cup)", 400, 27.0, 14.0, 25.0),
    ("Bistek Tagalog (1 serving)", 310, 26.0, 12.0, 17.0),
    ("Dinuguan (1 cup)", 280, 20.0, 8.0, 18.0),
    ("Bulalo (1 bowl w/ marrow)", 400, 28.0, 8.0, 28.0),
    ("Sinampalukang Manok (1 bowl)", 260, 22.0, 10.0, 14.0),
    ("Ginataang Gulay (1 cup)", 220, 6.0, 14.0, 16.0),
    ("Laing (1 cup)", 250, 6.0, 12.0, 20.0),
    ("Pinakbet (1 cup)", 180, 6.0, 18.0, 9.0),
    ("Tinolang Manok (1 bowl)", 240, 24.0, 8.0, 12.0),
    ("Nilagang Baka (1 bowl)", 300, 26.0, 10.0, 16.0),
    ("Lechon Kawali (100g)", 460, 22.0, 4.0, 40.0),
    ("Lechon Baboy (100g, roasted)", 400, 26.0, 0, 32.0),
    ("Crispy Pata (100g)", 480, 24.0, 3.0, 42.0),
    ("Longganisa (2 pieces, fried)", 280, 14.0, 6.0, 22.0),
    ("Tocino, pork (100g, cooked)", 300, 18.0, 12.0, 20.0),
    ("Tapa, beef (100g, cooked)", 260, 24.0, 6.0, 15.0),
    ("Corned Beef (1 cup, canned)", 250, 20.0, 4.0, 17.0),
    ("Sisig, pork (1 cup)", 420, 26.0, 6.0, 32.0),
    ("Embutido (1 slice)", 180, 10.0, 8.0, 12.0),
    ("Chicken Inasal (1 serving, w/ skin)", 350, 30.0, 2.0, 24.0),
    ("Pork Barbecue (2 skewers)", 260, 18.0, 8.0, 17.0),
    ("Chicken Barbecue (2 skewers)", 220, 20.0, 6.0, 13.0),
    ("Kilawin / Kinilaw na Isda (1 cup)", 150, 20.0, 6.0, 5.0),
    ("Ginataang Manok (1 cup)", 350, 22.0, 8.0, 26.0),
    ("Pork Humba (1 cup)", 380, 22.0, 14.0, 24.0),
    ("Chicken Curry, Filipino style (1 cup)", 300, 20.0, 12.0, 18.0),
    ("Beef Mechado (1 cup)", 340, 22.0, 14.0, 20.0),
    ("Paksiw na Isda (1 cup)", 200, 20.0, 6.0, 9.0),
    ("Paksiw na Baboy (1 cup)", 350, 20.0, 10.0, 24.0),
    ("Grilled Bangus / Inihaw na Bangus (1 whole)", 260, 30.0, 0, 15.0),
    ("Grilled Tilapia (1 whole)", 200, 28.0, 0, 9.0),
    ("Daing na Bangus (fried, 1 whole)", 300, 28.0, 4.0, 19.0),
    ("Tortang Talong (1 piece)", 180, 8.0, 6.0, 14.0),
    ("Tortang Giniling (1 slice)", 220, 14.0, 6.0, 15.0),
    ("Ginisang Monggo (1 bowl)", 220, 14.0, 30.0, 5.0),
    ("Ginisang Ampalaya (1 cup)", 150, 8.0, 8.0, 10.0),
    ("Chopsuey (1 cup)", 160, 8.0, 12.0, 9.0),
    ("Ginataang Kalabasa at Sitaw (1 cup)", 180, 5.0, 14.0, 12.0),

    # ===== Rice / noodle dishes =====
    ("Sinangag / Garlic Fried Rice (1 cup)", 250, 4.5, 40.0, 8.0),
    ("Java Rice (1 cup)", 270, 4.5, 42.0, 9.0),
    ("Bagnet Rice Meal (1 serving)", 620, 22.0, 45.0, 40.0),
    ("Pancit Canton (1 cup)", 280, 10.0, 35.0, 10.0),
    ("Pancit Bihon (1 cup)", 250, 8.0, 38.0, 7.0),
    ("Pancit Malabon (1 cup)", 320, 12.0, 40.0, 12.0),
    ("Pancit Palabok (1 cup)", 340, 12.0, 42.0, 13.0),
    ("Sotanghon Guisado (1 cup)", 260, 8.0, 36.0, 9.0),
    ("Lomi (1 bowl)", 350, 14.0, 45.0, 12.0),
    ("Mami, beef (1 bowl)", 380, 20.0, 45.0, 12.0),
    ("Arroz Caldo (1 bowl)", 300, 14.0, 40.0, 9.0),
    ("Lugaw, plain (1 bowl)", 150, 3.0, 32.0, 1.0),
    ("Goto (1 bowl)", 280, 14.0, 35.0, 9.0),
    ("Sopas (1 bowl)", 220, 10.0, 25.0, 8.0),
    ("Bam-i (1 cup)", 300, 12.0, 38.0, 10.0),

    # ===== Lumpia / snacks / street food =====
    ("Lumpiang Shanghai (5 pieces)", 300, 12.0, 24.0, 18.0),
    ("Lumpiang Sariwa (1 roll)", 150, 5.0, 22.0, 5.0),
    ("Lumpiang Togue (2 pieces)", 220, 6.0, 24.0, 11.0),
    ("Turon (1 piece)", 180, 2.0, 30.0, 6.0),
    ("Banana Cue (2 sticks)", 220, 1.5, 45.0, 5.0),
    ("Camote Cue (2 sticks)", 200, 1.5, 42.0, 4.0),
    ("Kwek Kwek (5 pieces)", 260, 10.0, 18.0, 16.0),
    ("Tokneneng (2 pieces)", 220, 9.0, 14.0, 14.0),
    ("Isaw, grilled (5 skewers)", 180, 12.0, 2.0, 14.0),
    ("Fishball (10 pieces w/ sauce)", 200, 8.0, 22.0, 9.0),
    ("Kikiam (5 pieces)", 220, 9.0, 16.0, 13.0),
    ("Siomai, pork (4 pieces)", 250, 12.0, 20.0, 13.0),
    ("Siomai, beef (4 pieces)", 230, 14.0, 18.0, 11.0),
    ("Empanada, Filipino (1 piece)", 280, 8.0, 30.0, 14.0),
    ("Pandesal (2 pieces)", 180, 6.0, 32.0, 3.0),
    ("Ensaymada (1 piece)", 320, 6.0, 40.0, 15.0),
    ("Taho (1 cup w/ sago and syrup)", 180, 8.0, 28.0, 4.0),
    ("Halo-Halo (1 regular serving)", 380, 6.0, 65.0, 11.0),
    ("Bibingka (1 slice)", 220, 4.0, 34.0, 8.0),
    ("Puto (3 pieces)", 150, 3.0, 30.0, 2.0),
    ("Puto Bumbong (2 pieces)", 200, 3.0, 38.0, 4.0),
    ("Kutsinta (2 pieces)", 160, 2.0, 34.0, 2.0),
    ("Sapin-Sapin (1 slice)", 230, 3.0, 40.0, 7.0),
    ("Biko (1 slice)", 260, 3.0, 46.0, 7.0),
    ("Palitaw (3 pieces)", 200, 4.0, 36.0, 5.0),
    ("Maja Blanca (1 slice)", 210, 3.0, 32.0, 8.0),
    ("Cassava Cake (1 slice)", 280, 4.0, 42.0, 11.0),
    ("Leche Flan (1 slice)", 260, 6.0, 34.0, 11.0),
    ("Polvoron (2 pieces)", 190, 3.0, 22.0, 10.0),
    ("Ube Halaya (1/2 cup)", 220, 2.0, 40.0, 6.0),
    ("Chicharon (1 cup)", 300, 20.0, 2.0, 24.0),
    ("Dried Mango (30g)", 100, 0.5, 24.0, 0.2),
    ("Otap (2 pieces)", 180, 2.0, 26.0, 8.0),

    # ===== Fruits/vegetables commonly eaten in PH =====
    ("Mango, ripe (1 medium)", 150, 1.4, 38.0, 0.6),
    ("Papaya (1 cup, cubed)", 62, 0.7, 16.0, 0.2),
    ("Pineapple (1 cup, cubed)", 82, 0.9, 22.0, 0.2),
    ("Watermelon (1 cup, cubed)", 46, 0.9, 11.0, 0.2),
    ("Lanzones (10 pieces)", 70, 0.8, 18.0, 0.2),
    ("Rambutan (10 pieces)", 75, 0.9, 18.0, 0.2),
    ("Guyabano / Soursop (1 cup)", 148, 2.3, 37.0, 0.7),
    ("Calamansi Juice (1 glass, sweetened)", 90, 0.2, 22.0, 0.1),
    ("Buko / Coconut Water (1 glass)", 45, 0.5, 9.0, 0.5),
    ("Kangkong, sauteed (1 cup)", 90, 4.0, 6.0, 6.0),
    ("Malunggay Soup / Tinola gulay (1 bowl)", 90, 6.0, 8.0, 3.0),

    # ===== Drinks / merienda beverages =====
    ("Sago't Gulaman (1 glass)", 180, 0.5, 44.0, 0.2),
    ("Milk Tea, classic (16oz)", 300, 3.0, 60.0, 6.0),
    ("Three-in-One Coffee (1 sachet)", 110, 1.0, 18.0, 3.5),
    ("Buko Pandan (1 cup dessert)", 260, 3.0, 34.0, 12.0),
]


class Command(BaseCommand):
    help = 'Seeds the FoodLog table with common foods (including a large Filipino food list) and syncs them to Firebase (if configured).'

    def handle(self, *args, **options):
        created_count = 0
        skipped_count = 0
        synced_count = 0
        firebase_skipped = 0

        for name, calories, protein, carbs, fats in FOODS:
            obj, created = FoodLog.objects.get_or_create(
                food_name=name,
                defaults={
                    'calories': calories,
                    'protein': protein,
                    'carbs': carbs,
                    'fats': fats,
                }
            )

            if created:
                created_count += 1

                try:
                    firebase_key = sync_food_database_record(obj)
                except Exception as error:
                    firebase_key = None
                    self.stdout.write(self.style.WARNING(
                        f'Added locally, but Firebase sync error for "{name}": {error}'
                    ))
                    firebase_skipped += 1
                    continue

                if firebase_key:
                    synced_count += 1
                    self.stdout.write(self.style.SUCCESS(f'Added + synced: {name}'))
                else:
                    firebase_skipped += 1
                    self.stdout.write(self.style.WARNING(f'Added locally but Firebase sync failed: {name}'))
            else:
                skipped_count += 1
                self.stdout.write(f'Already exists, skipped: {name}')

        self.stdout.write(self.style.SUCCESS(
            f'\nDone. Created: {created_count}, Skipped (already existed): {skipped_count}, '
            f'Synced to Firebase: {synced_count}, Firebase skipped/failed: {firebase_skipped}'
        ))

        if firebase_skipped > 0:
            self.stdout.write(self.style.WARNING(
                '\nNote: Some items were not synced to Firebase. This is fine for now — '
                'your local FoodLog table (used for search suggestions) is already populated. '
                'Fix FIREBASE_CONFIG in settings.py later to enable Firebase sync.'
            ))