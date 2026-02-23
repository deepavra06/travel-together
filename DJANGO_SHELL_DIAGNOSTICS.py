# ================================================================
# DJANGO SHELL COMMANDS FOR VERIFICATION & DIAGNOSTICS
# ================================================================
# Run these commands in Django shell: python manage.py shell
# Copy-paste each command to diagnose and verify fixes
# ================================================================

# ============ STEP 1: Check Database Schema ============
# Shows all TravelProfile fields in database
from django.db import connection
cursor = connection.cursor()
cursor.execute("PRAGMA table_info(user_travelprofile);")
for row in cursor.fetchall():
    print(f"Column: {row[1]:25} | Type: {row[2]:10} | Nullable: {row[3]}")
print("\n✓ If you see many columns with 'NOT NULL' (value 1), those NEED null=True fix")

# ============ STEP 2: Check if Profiles Exist ============
from user.models import TravelProfile
from django.contrib.auth.models import User

print(f"\nTotal Users: {User.objects.count()}")
print(f"Total Profiles: {TravelProfile.objects.count()}")
print("\n✓ If Profile count is 0 or much lower than User count, profiles aren't saving")

# ============ STEP 3: List All Profiles ============
for profile in TravelProfile.objects.all():
    print(f"Profile: {profile.user.username}")
    print(f"  - Bio: {profile.bio or 'EMPTY'}")
    print(f"  - Destination: {profile.primary_destination or 'EMPTY'}")
    print(f"  - Completeness: {profile.calculate_profile_completeness()}%")
    print()

# ============ STEP 4: Check Single User's Profile ============
# Replace 'testuser' with actual username
try:
    user = User.objects.get(username='testuser')
    profile = user.travel_profile
    print(f"User: {user.username}")
    print(f"Profile exists: YES")
    print(f"Profile ID: {profile.id}")
    print(f"Bio: '{profile.bio}'")
    print(f"Age: {profile.age}")
    print(f"Gender: {profile.gender}")
    print(f"Travel Style: {profile.travel_style}")
    print(f"Completeness: {profile.calculate_profile_completeness()}%")
except User.DoesNotExist:
    print("User not found")
except TravelProfile.DoesNotExist:
    print("Profile doesn't exist for this user - create one with setup_profile view")

# ============ STEP 5: Check Destinations ============
from user.models import TravelDestination
print(f"\nTotal Destinations: {TravelDestination.objects.count()}")
for dest in TravelDestination.objects.all()[:5]:
    print(f"  - {dest.name} ({dest.region})")
print("\n✓ If 0 destinations, need to create them or they're not in database")

# ============ STEP 6: Test Profile Creation ============
# Create a test profile manually to verify model.save() works
test_user = User.objects.get(username='testuser')
try:
    profile = TravelProfile.objects.create(user=test_user)
    profile.bio = "Test bio from shell"
    profile.age = 25
    profile.gender = "Male"
    profile.travel_style = "Adventure"
    profile.budget_range = "$1000-$5000"
    profile.save()
    print(f"✓ Manual save succeeded!")
    print(f"  Profile ID: {profile.id}")
    print(f"  Completeness: {profile.calculate_profile_completeness()}%")
except Exception as e:
    print(f"✗ Manual save failed: {e}")
    import traceback
    traceback.print_exc()

# ============ STEP 7: Test Matching Algorithm ============
from user.matching import get_suggested_partners
test_user = User.objects.get(username='testuser')
matches = get_suggested_partners(test_user, limit=5)
print(f"\nMatches found for {test_user.username}: {len(matches)}")
for match in matches:
    print(f"  - {match.user.username} (Compatibility: {match.get('compatibility_score', 0)}%)")

# ============ STEP 8: Debug Specific Profile Field ============
# Use this to diagnose any specific field issues
profile = TravelProfile.objects.first()
print(f"\nProfile field types and values:")
for field in profile._meta.get_fields():
    try:
        value = getattr(profile, field.name, None)
        field_type = type(field).__name__
        print(f"  {field.name:25} ({field_type:20}) = {value}")
    except:
        pass

# ============ STEP 9: Check Migrations Applied ============
from django.db import connection
tables = connection.introspection.table_names()
print(f"\nDatabase tables: {', '.join(tables)}")
print("\n✓ Should see: user_travelprofile, user_traveldestination, user_travelrequest, etc.")
print("✗ If missing, run: python manage.py migrate")

# ============ STEP 10: Raw SQL Query Test ============
# Direct database check
cursor = connection.cursor()
cursor.execute("SELECT COUNT(*) FROM user_travelprofile;")
count = cursor.fetchone()[0]
print(f"\nDirect SQL - Profiles in DB: {count}")

cursor.execute("SELECT user_id, bio, age FROM user_travelprofile LIMIT 5;")
for row in cursor.fetchall():
    print(f"  User ID: {row[0]}, Bio: {row[1]}, Age: {row[2]}")

# ================================================================
# WHAT TO DO WITH THESE COMMANDS:
# 1. Open terminal: python manage.py shell
# 2. Copy-paste commands one at a time
# 3. Look for ✓ or ✗ indicators
# 4. Fix any issues found (see TROUBLESHOOTING below)
# ================================================================

# QUICK TROUBLESHOOTING FLOWCHART:
# 
# Issue: "ProgrammingError: no such table"
# → Fix: python manage.py migrate
#
# Issue: "IntegrityError: NOT NULL constraint failed"
# → Fix: Replace models.py with CORRECTED_MODELS.py (adds null=True/blank=True)
#
# Issue: "Image not uploaded"
# → Fix: Add enctype="multipart/form-data" to form tag (in HTML)
#
# Issue: "Profile completeness stuck at 0%"
# → Fix: Verify profile has fields filled (use STEP 4 above)
#
# Issue: "Discover shows no matches"
# → Fix: Ensure at least 2 profiles exist with same destination (use STEP 3)
#
# ================================================================
