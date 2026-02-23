#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'travel_together.settings')
django.setup()

from user.models import TravelDestination

destinations = [
    {'name': 'Paris', 'region': 'Europe', 'description': 'City of Love', 'best_season': 'April-October'},
    {'name': 'Tokyo', 'region': 'Asia', 'description': 'Land of Rising Sun', 'best_season': 'March-May'},
    {'name': 'New York', 'region': 'Americas', 'description': 'The Big Apple', 'best_season': 'May-September'},
    {'name': 'Sydney', 'region': 'Oceania', 'description': 'Australia', 'best_season': 'September-May'},
    {'name': 'Dubai', 'region': 'Americas', 'description': 'Desert Paradise', 'best_season': 'October-April'},
    {'name': 'Barcelona', 'region': 'Europe', 'description': 'Beach & Culture', 'best_season': 'May-September'},
    {'name': 'Bangkok', 'region': 'Asia', 'description': 'Exotic Adventure', 'best_season': 'November-February'},
    {'name': 'Los Angeles', 'region': 'Americas', 'description': 'City of Angels', 'best_season': 'Year-round'},
]

print("\n=== Creating Destinations ===")
for dest_data in destinations:
    dest, created = TravelDestination.objects.get_or_create(**dest_data)
    if created:
        print(f"✓ Created: {dest.name} ({dest.region})")
    else:
        print(f"• Already exists: {dest.name}")

print(f"\n✓ Total destinations in DB: {TravelDestination.objects.count()}")
print("=== Complete ===\n")
