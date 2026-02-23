from django.core.management.base import BaseCommand
from user.models import TravelDestination


class Command(BaseCommand):
    help = 'Populate travel destinations'

    def handle(self, *args, **options):
        destinations_data = [
            # Asia
            ("Bangkok", "Asia", "Thailand's vibrant capital - temples, street food, nightlife", "November-February"),
            ("Bali", "Asia", "Indonesian paradise - beaches, rice terraces, culture", "April-October"),
            ("Tokyo", "Asia", "Japan's bustling capital - technology, tradition, food", "March-May, September-November"),
            ("Singapore", "Asia", "Modern city-state - futuristic architecture, diverse culture", "February-April"),
            ("Vietnam (Hanoi/HCMC)", "Asia", "Affordable and authentic - markets, nature, street food", "September-November"),
            ("Phuket", "Asia", "Thai island paradise - beaches and island hopping", "November-March"),
            ("Chiang Mai", "Asia", "Northern Thailand - mountains, temples, trekking", "October-February"),
            
            # Europe
            ("Barcelona", "Europe", "Spain's vibrant city - architecture, beaches, culture", "April-June, September-October"),
            ("Paris", "Europe", "The City of Light - romance, art, cuisine", "April-May, September-October"),
            ("Rome", "Europe", "Eternal City - history, art, amazing food", "April-May, September-October"),
            ("Amsterdam", "Europe", "Netherlands capital - canals, bikes, museums", "April-May, September-October"),
            ("Berlin", "Europe", "Germany's capital - history, culture, nightlife", "May-September"),
            ("Venice", "Europe", "City of canals - romantic, historic, unique", "April-May, September-October"),
            ("London", "Europe", "UK capital - history, culture, shopping", "May-September"),
            ("Swiss Alps", "Europe", "Mountain paradise - hiking, skiing, nature", "June-September, December-March"),
            
            # Americas
            ("New York", "Americas", "The city that never sleeps - culture, food, energy", "May-September, October-November"),
            ("Los Angeles", "Americas", "California sunshine - beaches, entertainment, nature", "April-October"),
            ("Rio de Janeiro", "Americas", "Iconic beaches and mountains - carnival vibes", "December-March"),
            ("Mexico City", "Americas", "Colonial capital - art, food, history", "March-May"),
            ("Cancun", "Americas", "Caribbean paradise - beaches, Mayan ruins", "November-March"),
            ("Machu Picchu/Peru", "Americas", "Ancient wonder - history, nature, adventure", "May-September"),
            
            # Africa
            ("Cairo", "Africa", "Egypt's capital - pyramids, history, culture", "October-April"),
            ("Marrakech", "Africa", "Morocco - souks, deserts, culture", "September-November, March-May"),
            ("Cape Town", "Africa", "South Africa - mountains, beaches, wildlife", "December-February, September-November"),
            ("Safari Kenya", "Africa", "African wildlife - Big Five, nature", "June-August, December-February"),
            
            # Oceania
            ("Sydney", "Oceania", "Australia's coastal gem - beaches, opera house", "September-November, December-February"),
            ("Auckland", "Oceania", "New Zealand - adventure, nature, culture", "December-February, September-November"),
            ("Fiji", "Oceania", "Island paradise - beaches, diving, relaxation", "May-October"),
            ("Great Barrier Reef", "Oceania", "World's largest reef - diving, snorkeling", "May-October"),
        ]

        self.stdout.write("Creating travel destinations...")

        for name, region, description, season in destinations_data:
            dest, created = TravelDestination.objects.get_or_create(
                name=name,
                defaults={
                    'region': region,
                    'description': description,
                    'best_season': season,
                }
            )
            status = "✓ Created" if created else "• Already exists"
            self.stdout.write(f"{status}: {name}")

        self.stdout.write(self.style.SUCCESS("\nDone! Destinations populated."))
