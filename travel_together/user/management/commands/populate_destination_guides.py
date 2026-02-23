from django.core.management.base import BaseCommand
from user.models import DestinationGuide


SAMPLE_GUIDES = [
    {
        "name": "Goa",
        "country": "India",
        "description": "Goa is a vibrant coastal destination known for beaches, Portuguese heritage, nightlife, and laid-back culture.",
        "best_time": "November to February",
        "avg_budget": "₹2,500 - ₹6,000 per day",
        "cover_image": "https://images.unsplash.com/photo-1512343879784-a960bf40e7f2?auto=format&fit=crop&w=1400&q=80",
        "tourist_spots": ["Baga Beach", "Fort Aguada", "Dudhsagar Falls", "Basilica of Bom Jesus", "Anjuna Flea Market"],
    },
    {
        "name": "Manali",
        "country": "India",
        "description": "Manali is a mountain escape with snowy peaks, river valleys, adventure sports, and scenic road trips.",
        "best_time": "October to June",
        "avg_budget": "₹2,000 - ₹5,000 per day",
        "cover_image": "https://images.unsplash.com/photo-1626621341517-bbf3d9990a23?auto=format&fit=crop&w=1400&q=80",
        "tourist_spots": ["Solang Valley", "Rohtang Pass", "Hidimba Temple", "Old Manali", "Jogini Falls"],
    },
    {
        "name": "Paris",
        "country": "France",
        "description": "Paris offers timeless architecture, iconic museums, romantic boulevards, and world-class food culture.",
        "best_time": "April to June, September to October",
        "avg_budget": "€110 - €220 per day",
        "cover_image": "https://images.unsplash.com/photo-1502602898657-3e91760cbb34?auto=format&fit=crop&w=1400&q=80",
        "tourist_spots": ["Eiffel Tower", "Louvre Museum", "Montmartre", "Notre-Dame", "Seine River Cruise"],
    },
]


class Command(BaseCommand):
    help = "Populate sample destination guides for TravelMate"

    def handle(self, *args, **options):
        created_count = 0
        for data in SAMPLE_GUIDES:
            guide, created = DestinationGuide.objects.update_or_create(
                name=data["name"],
                country=data["country"],
                defaults={
                    "description": data["description"],
                    "best_time": data["best_time"],
                    "avg_budget": data["avg_budget"],
                    "cover_image": data["cover_image"],
                    "tourist_spots": data["tourist_spots"],
                },
            )
            if created:
                created_count += 1
            self.stdout.write(self.style.SUCCESS(f"Upserted guide: {guide.name}, {guide.country}"))

        self.stdout.write(self.style.SUCCESS(f"Done. Created {created_count} new destination guides."))
