from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from django.db.models import Q
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.conf import settings
from django.urls import reverse
from urllib.parse import quote_plus, quote
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError
import json
import re
from datetime import timedelta

# Legacy imports
from .models import TravelGroup, GroupMember

# New models for matching platform
from .models import (
    TravelDestination, 
    TravelProfile, 
    TravelRequest, 
    TravelReview,
    DestinationGuide,
    DestinationSuggestion,
    Attraction,
    ImageGallery,
)
from .models import Block, Report, Shortlist, Message, TravelAvailability

# Matching algorithm
from .matching import (
    get_suggested_partners, 
    get_request_status_summary
)


SEARCH_STOPWORDS = {
    'trip', 'to', 'travel', 'visiting', 'visit', 'holiday', 'vacation',
    'in', 'at', 'for', 'a', 'an', 'the', 'my', 'plan', 'plans'
}

POPULAR_SEARCHES = [
    'Goa', 'Manali', 'Paris', 'Japan', 'Europe', 'Asia', 'Bali', 'Dubai', 'Bangkok', 'Istanbul'
]

FALLBACK_GALLERY_IMAGE = "https://picsum.photos/1200/800?travel"
FALLBACK_ATTRACTION_IMAGE = "https://picsum.photos/800/500?landmark"

CONTINENT_POPULAR_DESTINATIONS = {
    'asia': ['Tokyo', 'Bangkok', 'Bali', 'Seoul', 'Singapore', 'Dubai'],
    'europe': ['Paris', 'Rome', 'Barcelona', 'Amsterdam', 'Prague', 'Istanbul'],
    'africa': ['Cape Town', 'Marrakech', 'Cairo', 'Zanzibar', 'Nairobi', 'Victoria Falls'],
    'americas': ['New York', 'Rio de Janeiro', 'Toronto', 'Cusco', 'Mexico City', 'San Francisco'],
    'oceania': ['Sydney', 'Melbourne', 'Auckland', 'Queenstown', 'Perth', 'Gold Coast'],
}

SOUTHERN_HEMISPHERE_HINTS = {
    'australia', 'new zealand', 'argentina', 'chile', 'south africa', 'peru',
    'brazil', 'uruguay', 'bolivia', 'fiji', 'tasmania'
}


def _extract_destination_candidates(raw_query):
    cleaned = re.sub(r'[^a-zA-Z\s]', ' ', (raw_query or '').strip().lower())
    tokens = [token for token in cleaned.split() if token and token not in SEARCH_STOPWORDS]

    if not tokens and cleaned.strip():
        tokens = cleaned.split()

    candidates = []
    if tokens:
        candidates.append(' '.join(tokens))
        candidates.extend(tokens)

    original_clean = (raw_query or '').strip()
    if original_clean:
        candidates.append(original_clean)

    deduped = []
    for value in candidates:
        normalized = value.strip().lower()
        if normalized and normalized not in deduped:
            deduped.append(normalized)
    return deduped


def _clean_destination_query(raw_query):
    cleaned = re.sub(r'[^a-zA-Z\s]', ' ', (raw_query or '').strip().lower())
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    tokens = [token for token in cleaned.split() if token not in SEARCH_STOPWORDS]
    return ' '.join(tokens).strip(), tokens


def _is_continent_query(cleaned_query):
    return cleaned_query in CONTINENT_POPULAR_DESTINATIONS


def _get_estimated_budget(destination_name, country):
    key = f"{destination_name} {country}".lower()
    if any(word in key for word in ['switzerland', 'norway', 'iceland', 'singapore', 'paris', 'tokyo']):
        return '$120 - $220/day'
    if any(word in key for word in ['india', 'nepal', 'thailand', 'vietnam', 'indonesia', 'bali', 'goa']):
        return '$35 - $90/day'
    return '$60 - $140/day'


def _get_best_time_hint(destination_name, country):
    key = f"{destination_name} {country}".lower()
    if any(hint in key for hint in SOUTHERN_HEMISPHERE_HINTS):
        return 'November to March (ideal season)'
    return 'October to April (ideal season)'


def _generate_default_tourist_spots(destination_name):
    return [
        f"{destination_name} City Center",
        f"{destination_name} Old Town",
        f"{destination_name} Local Market",
        f"{destination_name} Waterfront",
        f"{destination_name} Cultural Museum",
    ]


def _fetch_wikipedia_summary(destination_name):
    endpoint = f"https://en.wikipedia.org/api/rest_v1/page/summary/{quote(destination_name)}"
    headers = {
        'User-Agent': 'TravelMate/1.0 (DestinationDiscovery)'
    }
    try:
        request = Request(endpoint, headers=headers)
        with urlopen(request, timeout=8) as response:
            payload = json.loads(response.read().decode('utf-8'))

        description = payload.get('extract') or payload.get('description') or ''
        thumbnail = ''
        if isinstance(payload.get('thumbnail'), dict):
            thumbnail = payload['thumbnail'].get('source', '')

        title = payload.get('title', destination_name)
        country_guess = payload.get('description', '')
        return {
            'title': title,
            'description': description,
            'thumbnail': thumbnail,
            'country_guess': country_guess,
            'success': bool(description),
        }
    except (URLError, HTTPError, TimeoutError, json.JSONDecodeError):
        return {
            'title': destination_name,
            'description': '',
            'thumbnail': '',
            'country_guess': '',
            'success': False,
        }


def _fetch_unsplash_images(destination_name, count=3):
    access_key = getattr(settings, 'UNSPLASH_ACCESS_KEY', '').strip()
    if not access_key:
        return [f"https://picsum.photos/seed/{quote(destination_name)}{index}/1200/800" for index in range(1, count + 1)]

    endpoint = (
        "https://api.unsplash.com/search/photos"
        f"?query={quote(destination_name + ' travel landscape')}&per_page={count}&orientation=landscape"
    )
    headers = {
        'Authorization': f'Client-ID {access_key}',
        'Accept-Version': 'v1',
    }

    try:
        request = Request(endpoint, headers=headers)
        with urlopen(request, timeout=8) as response:
            payload = json.loads(response.read().decode('utf-8'))

        results = payload.get('results', []) if isinstance(payload, dict) else []
        urls = []
        for item in results:
            image_url = item.get('urls', {}).get('regular')
            if image_url:
                urls.append(image_url)

        if not urls:
            return [f"https://picsum.photos/seed/{quote(destination_name)}{index}/1200/800" for index in range(1, count + 1)]

        while len(urls) < count:
            urls.append(urls[-1])

        return urls[:count]
    except (URLError, HTTPError, TimeoutError, json.JSONDecodeError):
        return [f"https://picsum.photos/seed/{quote(destination_name)}{index}/1200/800" for index in range(1, count + 1)]


def _fetch_wikipedia_attractions(destination_name, count=5):
    endpoint = (
        "https://en.wikipedia.org/w/api.php"
        f"?action=opensearch&search={quote(destination_name + ' attractions')}&limit={count}&namespace=0&format=json"
    )
    headers = {
        'User-Agent': 'TravelMate/1.0 (DestinationDiscovery)'
    }
    try:
        request = Request(endpoint, headers=headers)
        with urlopen(request, timeout=8) as response:
            payload = json.loads(response.read().decode('utf-8'))

        if not isinstance(payload, list) or len(payload) < 4:
            return []

        titles = payload[1] if isinstance(payload[1], list) else []
        descriptions = payload[2] if isinstance(payload[2], list) else []

        attractions = []
        for index, title in enumerate(titles[:count]):
            desc = descriptions[index] if index < len(descriptions) and descriptions[index] else f"Popular attraction near {destination_name}."
            attractions.append({
                'name': title,
                'short_description': desc[:300],
                'map_query': title,
            })
        return attractions
    except (URLError, HTTPError, TimeoutError, json.JSONDecodeError):
        return []


def _ensure_gallery_for_destination(destination):
    existing = list(destination.gallery_items.all().order_by('sort_order', 'id'))
    if existing:
        return existing

    urls = destination.image_gallery if isinstance(destination.image_gallery, list) and destination.image_gallery else []
    if not urls:
        urls = _fetch_unsplash_images(destination.name, count=3)

    gallery_items = []
    for index, image_url in enumerate(urls[:3]):
        safe_url = (image_url or '').strip() or FALLBACK_GALLERY_IMAGE
        gallery_items.append(
            ImageGallery.objects.create(
                destination=destination,
                image_url=safe_url,
                alt_text=f"{destination.name} view {index + 1}",
                source='Unsplash' if 'unsplash' in safe_url else 'Fallback',
                sort_order=index,
            )
        )

    if not destination.cover_image:
        destination.cover_image = gallery_items[0].image_url if gallery_items else FALLBACK_GALLERY_IMAGE
        destination.save(update_fields=['cover_image'])

    if not isinstance(destination.image_gallery, list) or not destination.image_gallery:
        destination.image_gallery = [item.image_url for item in gallery_items]
        destination.save(update_fields=['image_gallery'])

    return gallery_items


def _ensure_attractions_for_destination(destination):
    existing = list(destination.attractions.all().order_by('sort_order', 'name'))
    if existing:
        return existing

    generated = []
    if isinstance(destination.tourist_spots, list) and destination.tourist_spots:
        for index, spot in enumerate(destination.tourist_spots[:5]):
            generated.append({
                'name': spot,
                'short_description': f"A highly recommended attraction in {destination.name}.",
                'map_query': f"{spot}, {destination.name}",
            })

    if not generated:
        generated = _fetch_wikipedia_attractions(destination.name, count=5)

    if not generated:
        defaults = _generate_default_tourist_spots(destination.name)
        generated = [
            {
                'name': spot,
                'short_description': f"One of the most visited spots in {destination.name}.",
                'map_query': f"{spot}, {destination.name}",
            }
            for spot in defaults[:5]
        ]

    attractions = []
    for index, item in enumerate(generated[:5]):
        attr_name = (item.get('name') or '').strip()[:150]
        if not attr_name:
            continue
        attr_desc = (item.get('short_description') or f"Popular attraction in {destination.name}.")[:300]
        map_query = (item.get('map_query') or f"{attr_name}, {destination.name}")[:300]
        image_url = f"https://picsum.photos/seed/{quote(attr_name + destination.name)}/800/500"

        attraction, _ = Attraction.objects.get_or_create(
            destination=destination,
            name=attr_name,
            defaults={
                'short_description': attr_desc,
                'image_url': image_url or FALLBACK_ATTRACTION_IMAGE,
                'map_query': map_query,
                'sort_order': index,
            }
        )
        attractions.append(attraction)

    if not destination.tourist_spots:
        destination.tourist_spots = [item.name for item in attractions]
        destination.save(update_fields=['tourist_spots'])

    return attractions


# ============= LEGACY VIEWS (Keep for backward compatibility) =============

def home(request):
    """Home page - list travel groups (legacy)"""
    groups = TravelGroup.objects.all()
    context = {
        'groups': groups,
        'user': request.user
    }
    return render(request, 'user/home.html', context)


def register(request):
    """User registration with complete error handling"""
    
    if request.method == "POST":
        print("\n=== REGISTER POST DEBUG ===")
        print(f"POST Data: {request.POST.dict()}")
        
        try:
            # Extract all fields from form
            first_name = request.POST.get('first_name', '').strip()
            last_name = request.POST.get('last_name', '').strip()
            username = request.POST.get('username', '').strip()
            email = request.POST.get('email', '').strip()
            password1 = request.POST.get('password1', '')
            password2 = request.POST.get('password2', '')
            
            print(f"first_name: {first_name}")
            print(f"last_name: {last_name}")
            print(f"username: {username}")
            print(f"email: {email}")
            print(f"password1 length: {len(password1)}")
            print(f"password2 length: {len(password2)}")
            
            # VALIDATION 1: Check all required fields
            if not first_name:
                return render(request, 'user/register.html', 
                            {'error': 'First name is required'})
            if not last_name:
                return render(request, 'user/register.html', 
                            {'error': 'Last name is required'})
            if not username:
                return render(request, 'user/register.html', 
                            {'error': 'Username is required'})
            if not email:
                return render(request, 'user/register.html', 
                            {'error': 'Email is required'})
            if not password1:
                return render(request, 'user/register.html', 
                            {'error': 'Password is required'})
            
            # VALIDATION 2: Check password confirmation
            if password1 != password2:
                return render(request, 'user/register.html', {
                    'error': 'Passwords do not match',
                    'first_name': first_name,
                    'last_name': last_name,
                    'username': username,
                    'email': email
                })
            
            # VALIDATION 3: Check password strength
            if len(password1) < 6:
                return render(request, 'user/register.html', {
                    'error': 'Password must be at least 6 characters',
                    'first_name': first_name,
                    'last_name': last_name,
                    'username': username,
                    'email': email
                })
            
            # VALIDATION 4: Check for duplicate username
            if User.objects.filter(username=username).exists():
                return render(request, 'user/register.html', {
                    'error': 'Username already taken',
                    'first_name': first_name,
                    'last_name': last_name,
                    'email': email
                })
            
            # VALIDATION 5: Check for duplicate email
            if User.objects.filter(email=email).exists():
                return render(request, 'user/register.html', {
                    'error': 'Email already registered',
                    'first_name': first_name,
                    'last_name': last_name,
                    'username': username
                })

            # VALIDATION 6: Prevent database length errors (important for PostgreSQL deployment)
            if len(username) > 150:
                return render(request, 'user/register.html', {
                    'error': 'Username cannot exceed 150 characters',
                    'first_name': first_name,
                    'last_name': last_name,
                    'email': email
                })
            if len(first_name) > 150:
                return render(request, 'user/register.html', {
                    'error': 'First name cannot exceed 150 characters',
                    'last_name': last_name,
                    'username': username,
                    'email': email
                })
            if len(last_name) > 150:
                return render(request, 'user/register.html', {
                    'error': 'Last name cannot exceed 150 characters',
                    'first_name': first_name,
                    'username': username,
                    'email': email
                })
            if len(email) > 254:
                return render(request, 'user/register.html', {
                    'error': 'Email cannot exceed 254 characters',
                    'first_name': first_name,
                    'last_name': last_name,
                    'username': username
                })
            
            # CREATE USER - with first/last names
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password1,
                first_name=first_name,
                last_name=last_name
            )
            print(f"✓ User created. ID: {user.id}, Username: {user.username}")
            
            # CREATE TRAVEL PROFILE
            profile = TravelProfile.objects.create(user=user)
            print(f"✓ Travel profile created. ID: {profile.id}")
            print("=== END DEBUG ===\n")
            
            # Redirect to login
            return redirect('login')
        
        except Exception as e:
            print(f"❌ ERROR: {str(e)}")
            import traceback
            print(traceback.format_exc())
            print("=== END DEBUG ===\n")
            
            # Return error to template
            return render(request, 'user/register.html', {
                'error': f'Registration failed: {str(e)}',
                'first_name': request.POST.get('first_name', ''),
                'last_name': request.POST.get('last_name', ''),
                'username': request.POST.get('username', ''),
                'email': request.POST.get('email', ''),
            })
    
    # GET request - render empty form
    return render(request, 'user/register.html')


def login_user(request):
    """User login with comprehensive error handling"""
    if request.method == "POST":
        print("\n=== LOGIN POST DEBUG ===")
        print(f"POST Data: {request.POST.dict()}")
        
        try:
            username = request.POST.get('username', '').strip()
            password = request.POST.get('password', '')
            
            print(f"username: {username}")
            print(f"password length: {len(password)}")
            
            # Validate required fields
            if not username:
                return render(request, 'user/login.html', 
                            {'error': 'Username is required', 'username': username})
            if not password:
                return render(request, 'user/login.html', 
                            {'error': 'Password is required', 'username': username})

            # Authenticate user
            user = authenticate(request, username=username, password=password)
            
            if user is not None:
                print(f"✓ Authentication successful for user: {user.username}")
                login(request, user)
                print("=== END DEBUG ===\n")
                
                # Get next URL from GET parameters or default to discover
                next_url = request.GET.get('next', 'discover')
                return redirect(next_url)
            else:
                print(f"❌ Authentication failed for username: {username}")
                print("=== END DEBUG ===\n")
                return render(request, 'user/login.html', {
                    'error': 'Invalid username or password',
                    'username': username
                })
        
        except Exception as e:
            print(f"ERROR: {str(e)}")
            import traceback
            print(traceback.format_exc())
            print("=== END DEBUG ===\n")
            return render(request, 'user/login.html', {
                'error': f'Login failed: {str(e)}',
                'username': request.POST.get('username', '')
            })

    return render(request, 'user/login.html')


@login_required
def create_group(request):
    """Create travel group (legacy)"""
    if request.method == "POST":
        group_name = request.POST.get('group_name', '').strip()
        destination = request.POST.get('destination', '').strip()
        description = request.POST.get('description', '').strip()
        is_private = 'is_private' in request.POST
        
        # Validate required fields
        if not group_name:
            return render(request, 'user/create_group.html', {'error': 'Group name is required'})
        if not destination:
            return render(request, 'user/create_group.html', {'error': 'Destination is required'})

        TravelGroup.objects.create(
            owner=request.user,
            group_name=group_name,
            destination=destination,
            description=description,
            is_private=is_private
        )

        return redirect('/')

    return render(request, 'user/create_group.html')


@login_required(login_url='/login/')
def join_group(request, group_id):
    """Join travel group (legacy)"""
    try:
        group = TravelGroup.objects.get(id=group_id)
        
        existing = GroupMember.objects.filter(user=request.user, group=group).exists()
        
        if not existing:
            GroupMember.objects.create(
                user=request.user,
                group=group,
                status='Approved'
            )
        
        return redirect('/')
    except TravelGroup.DoesNotExist:
        return redirect('/')


def logout_user(request):
    """User logout"""
    logout(request)
    return redirect('/')


@login_required(login_url='/login/')
def dashboard(request):
    """Main dashboard - unified view of all travel activities"""
    try:
        travel_profile = request.user.travel_profile
    except TravelProfile.DoesNotExist:
        travel_profile = TravelProfile.objects.create(user=request.user)
    
    # Get request summary
    request_summary = get_request_status_summary(request.user)
    
    context = {
        'travel_profile': travel_profile,
        'profile_completeness': travel_profile.calculate_profile_completeness(),
        'sent_pending': request_summary['sent_pending'],
        'sent_accepted': request_summary['sent_accepted'],
        'received_pending': request_summary['received_pending'],
        'received_requests': request_summary['received_requests'],
        'accepted_partners': request_summary['accepted_partners'],
        # Legacy
        'created_groups': TravelGroup.objects.filter(owner=request.user),
        'joined_groups': GroupMember.objects.filter(user=request.user).select_related('group'),
    }
    return render(request, 'user/dashboard_enhanced.html', context)


# ============= NEW MATCHING PLATFORM VIEWS =============

@login_required(login_url='/login/')
@login_required(login_url='/login/')
def setup_profile(request):
    """
    ✅ CORRECTED: Profile setup with proper error handling & debugging
    
    KEY FIXES:
    1. Safe profile creation with try/except DoesNotExist
    2. Safe POST.get() usage (no KeyError)
    3. Proper file upload handling
    4. Auto-save calculation
    5. Clear success/error messages
    6. Debug logging for troubleshooting
    """
    
    # ==================== STEP 1: GET OR CREATE PROFILE ====================
    try:
        profile = request.user.travel_profile
        print(f"✓ Found existing profile for user: {request.user.username}")
    except TravelProfile.DoesNotExist:
        # Create new profile if doesn't exist
        profile = TravelProfile.objects.create(user=request.user)
        print(f"✓ Created NEW profile for user: {request.user.username}")
    
    # Get all destinations for dropdown
    destinations = TravelDestination.objects.all().order_by('name')
    
    # ==================== STEP 2: HANDLE POST REQUEST ====================
    if request.method == "POST":
        try:
            print("\n" + "="*60)
            print("SETUP_PROFILE POST DEBUG")
            print("="*60)
            print(f"User: {request.user.username}")
            print(f"Method: POST")
            
            # ========== EXTRACT ALL FORM DATA SAFELY ==========
            # Use .get() to avoid KeyError
            bio = request.POST.get('bio', '').strip()
            age_str = request.POST.get('age', '').strip()
            gender = request.POST.get('gender', '').strip()
            travel_style = request.POST.get('travel_style', 'Mixed').strip()
            budget_range = request.POST.get('budget_range', 'Mid-range').strip()
            travel_duration = request.POST.get('travel_duration', '1-4 weeks').strip()
            partner_preference = request.POST.get('partner_preference', 'Mixed').strip()
            primary_destination_id = request.POST.get('primary_destination', '').strip()
            languages = request.POST.get('languages', '').strip()
            quiz_q1 = request.POST.get('quiz_q1', '').strip()
            quiz_q2 = request.POST.get('quiz_q2', '').strip()
            quiz_q3 = request.POST.get('quiz_q3', '').strip()
            quiz_q4 = request.POST.get('quiz_q4', '').strip()
            
            # ========== BOOLEAN CHECKBOXES (ONLY PRESENT IF CHECKED) ==========
            available_for_travel = 'available_for_travel' in request.POST
            show_to_matches_only = 'show_to_matches_only' in request.POST
            
            print("\n[TEXT FIELDS]")
            print(f"  bio: {bio[:50] if bio else 'EMPTY'}...")
            print(f"  age (str): {age_str}")
            print(f"  gender: {gender}")
            print(f"  travel_style: {travel_style}")
            print(f"  budget_range: {budget_range}")
            print(f"  travel_duration: {travel_duration}")
            print(f"  partner_preference: {partner_preference}")
            print(f"  primary_destination_id: {primary_destination_id}")
            print(f"  languages: {languages}")
            print(f"  quiz_q1: {quiz_q1}")
            print(f"  quiz_q2: {quiz_q2}")
            print(f"  quiz_q3: {quiz_q3}")
            print(f"  quiz_q4: {quiz_q4}")
            print(f"\n[CHECKBOXES]")
            print(f"  available_for_travel: {available_for_travel}")
            print(f"  show_to_matches_only: {show_to_matches_only}")
            
            # ========== ASSIGN TO PROFILE MODEL ==========
            profile.bio = bio
            profile.gender = gender
            profile.travel_style = travel_style
            profile.budget_range = budget_range
            profile.travel_duration = travel_duration
            profile.partner_preference = partner_preference
            profile.languages = languages
            profile.quiz_q1 = quiz_q1 or None
            profile.quiz_q2 = quiz_q2 or None
            profile.quiz_q3 = quiz_q3 or None
            profile.quiz_q4 = quiz_q4 or None
            profile.available_for_travel = available_for_travel
            profile.show_to_matches_only = show_to_matches_only
            
            # ========== HANDLE NUMERIC FIELDS ==========
            # Age: Convert to int if provided, else None
            if age_str:
                try:
                    age_int = int(age_str)
                    if 18 <= age_int <= 120:
                        profile.age = age_int
                        print(f"\n✓ Age set to: {age_int}")
                    else:
                        print(f"\n⚠ Age out of range: {age_int} (must be 18-120)")
                        messages.warning(request, f"Age must be between 18-120. Got {age_int}")
                except ValueError:
                    print(f"\n✗ Age is not a valid integer: {age_str}")
                    messages.warning(request, f"Age must be a number")
            else:
                profile.age = None
                print(f"\n• Age not provided")
            
            # ========== HANDLE FOREIGN KEY FIELD ==========
            # Primary Destination: ForeignKey to TravelDestination
            if primary_destination_id:
                try:
                    destination_id = int(primary_destination_id)
                    # Verify destination exists
                    dest = TravelDestination.objects.get(id=destination_id)
                    profile.primary_destination_id = destination_id
                    print(f"\n✓ Destination set to: {dest.name} (ID: {destination_id})")
                except (ValueError, TypeError):
                    print(f"\n✗ Invalid destination ID (not integer): {primary_destination_id}")
                    messages.error(request, "Invalid destination selected")
                except TravelDestination.DoesNotExist:
                    print(f"\n✗ Destination not found: {destination_id}")
                    messages.error(request, "Selected destination not found")
            else:
                profile.primary_destination_id = None
                print(f"\n• Destination not provided")
            
            # ========== HANDLE FILE UPLOAD ==========
            # Profile Picture: ImageField
            if 'profile_picture' in request.FILES:
                profile_pic = request.FILES['profile_picture']
                print(f"\n[FILE UPLOAD]")
                print(f"  filename: {profile_pic.name}")
                print(f"  size: {profile_pic.size} bytes")
                profile.profile_picture = profile_pic
                print(f"  ✓ Profile picture updated")
            else:
                print(f"\n[FILE UPLOAD]")
                print(f"  • No new picture uploaded (keeping existing)")
            
            # ========== CALCULATE COMPLETENESS ==========
            # The model's save() method will auto-calculate this
            completeness_before = profile.calculate_profile_completeness()
            print(f"\n[COMPLETENESS BEFORE SAVE]")
            print(f"  Score: {completeness_before}%")
            print(f"  Profile Complete: {profile.is_profile_complete_enough()}")
            
            # ========== SAVE PROFILE TO DATABASE ==========
            print(f"\n[SAVING PROFILE]")
            profile.full_clean()
            profile.save()  # This triggers auto-calculation in model.save()
            print(f"  ✓ Profile saved successfully")
            print(f"  ID: {profile.id}")
            print(f"  Updated: {profile.updated_at}")
            
            # Reload to get calculated values
            profile.refresh_from_db()
            completeness_after = profile.calculate_profile_completeness()
            print(f"\n[COMPLETENESS AFTER SAVE]")
            print(f"  Score: {completeness_after}%")
            print(f"  Profile Complete: {profile.profile_complete}")
            print(f"  Personality Type: {profile.personality_type}")
            
            print("="*60)
            print("✓ SETUP_PROFILE POST SUCCESS\n")
            
            # Success message
            messages.success(request, f"Profile saved! Completeness: {completeness_after}%")
            
            # Redirect to discover
            return redirect('discover')

        except ValidationError as e:
            print(f"\n✗ VALIDATION ERROR in setup_profile POST: {str(e)}")
            if hasattr(e, 'message_dict'):
                for field_name, field_errors in e.message_dict.items():
                    messages.error(request, f"{field_name}: {', '.join(field_errors)}")
            else:
                messages.error(request, "; ".join(e.messages))

            context = {
                'profile': profile,
                'destinations': destinations,
                'travel_styles': TravelProfile.TRAVEL_STYLE_CHOICES,
                'budget_choices': TravelProfile.BUDGET_CHOICES,
                'duration_choices': TravelProfile.DURATION_CHOICES,
                'partner_choices': TravelProfile.PARTNER_PREFERENCE_CHOICES,
                'quiz_q1_choices': TravelProfile.QUIZ_Q1_CHOICES,
                'quiz_q2_choices': TravelProfile.QUIZ_Q2_CHOICES,
                'quiz_q3_choices': TravelProfile.QUIZ_Q3_CHOICES,
                'quiz_q4_choices': TravelProfile.QUIZ_Q4_CHOICES,
                'error': str(e)
            }
            return render(request, 'user/setup_profile_new.html', context)
        
        except Exception as e:
            """Catch any unexpected errors"""
            print(f"\n✗ ERROR in setup_profile POST: {str(e)}")
            import traceback
            print(traceback.format_exc())
            print("="*60 + "\n")
            
            messages.error(request, f"Error saving profile: {str(e)}")
            context = {
                'profile': profile,
                'destinations': destinations,
                'travel_styles': TravelProfile.TRAVEL_STYLE_CHOICES,
                'budget_choices': TravelProfile.BUDGET_CHOICES,
                'duration_choices': TravelProfile.DURATION_CHOICES,
                'partner_choices': TravelProfile.PARTNER_PREFERENCE_CHOICES,
                'error': str(e)
            }
            return render(request, 'user/setup_profile_new.html', context)
    
    # ==================== STEP 3: RENDER GET REQUEST ====================
    context = {
        'profile': profile,
        'destinations': destinations,
        'travel_styles': TravelProfile.TRAVEL_STYLE_CHOICES,
        'budget_choices': TravelProfile.BUDGET_CHOICES,
        'duration_choices': TravelProfile.DURATION_CHOICES,
        'partner_choices': TravelProfile.PARTNER_PREFERENCE_CHOICES,
        'quiz_q1_choices': TravelProfile.QUIZ_Q1_CHOICES,
        'quiz_q2_choices': TravelProfile.QUIZ_Q2_CHOICES,
        'quiz_q3_choices': TravelProfile.QUIZ_Q3_CHOICES,
        'quiz_q4_choices': TravelProfile.QUIZ_Q4_CHOICES,
        'completeness': profile.calculate_profile_completeness(),
    }
    return render(request, 'user/setup_profile_new.html', context)


@login_required(login_url='/login/')
def discover(request):
    """
    ✅ CORRECTED: Browse and discover travel partners
    
    KEY FIXES:
    1. Safe profile check (redirect if missing)
    2. Filter for complete profiles only
    3. Exclude current user
    4. Safe matching algorithm call
    5. Handle empty results gracefully
    6. Debug logging
    """
    
    print(f"\n[DISCOVER] User: {request.user.username}")
    
    # ==================== STEP 1: CHECK USER HAS PROFILE ====================
    try:
        user_profile = request.user.travel_profile
        print(f"  ✓ User has profile for user: {user_profile.user.username}")
        print(f"    Completeness: {user_profile.calculate_profile_completeness()}%")
    except TravelProfile.DoesNotExist:
        print(f"  ✗ User has NO profile - redirecting to setup")
        messages.warning(request, "Please complete your profile first to see matches!")
        return redirect('setup_profile')
    
    destination_filter = request.GET.get('destination', '').strip()
    destination_id = request.GET.get('destination_id', '').strip()
    destinations = TravelDestination.objects.all().order_by('name')

    # ==================== STEP 2: GET SUGGESTED PARTNERS ====================
    try:
        suggested_partners = get_suggested_partners(request.user, limit=12)

        if destination_id.isdigit():
            destination_id_int = int(destination_id)
            suggested_partners = [
                match for match in suggested_partners
                if match['profile'].primary_destination_id == destination_id_int
            ]
        elif destination_filter:
            destination_filter_lower = destination_filter.lower()
            suggested_partners = [
                match for match in suggested_partners
                if match['profile'].primary_destination and destination_filter_lower in match['profile'].primary_destination.name.lower()
            ]

        print(f"  ✓ Found {len(suggested_partners)} suggested partners")
        
        # DEBUG: Show first match details
        if suggested_partners:
            first = suggested_partners[0]
            print(f"    Top match: {first['user'].username} (score: {first['score']})")
    except Exception as e:
        print(f"  ✗ Error getting suggested partners: {str(e)}")
        import traceback
        print(traceback.format_exc())
        suggested_partners = []
        messages.error(request, "Error loading matches. Please try again.")
    
    # ==================== STEP 3: GET ADDITIONAL DATA ====================
    # Count of received requests
    received_requests_count = TravelRequest.objects.filter(
        receiver=request.user,
        status='pending'
    ).count()
    
    print(f"  • Received requests (pending): {received_requests_count}")
    
    # ==================== STEP 4: RENDER CONTEXT ====================
    context = {
        'suggested_partners': suggested_partners,
        'user_profile': user_profile,
        'received_requests_count': received_requests_count,
        'partners_count': len(suggested_partners),
        'destinations': destinations,
        'active_destination_filter': destination_filter,
        'active_destination_id': destination_id,
    }
    
    print(f"  ✓ Discover context ready\n")
    
    return render(request, 'user/discover.html', context)


def destination_search(request):
    """Intelligent destination search with DB, continent, and dynamic API fallback."""
    query = request.GET.get('q', '').strip()
    if not query:
        return render(request, 'user/no_result.html', {
            'searched_query': query,
            'popular_searches': POPULAR_SEARCHES,
            'error_message': 'Type a destination to begin your search.',
        })

    cleaned_query, tokens = _clean_destination_query(query)
    search_phrase = cleaned_query or query.lower().strip()

    if _is_continent_query(search_phrase):
        cards = []
        for place in CONTINENT_POPULAR_DESTINATIONS.get(search_phrase, [])[:6]:
            existing = DestinationGuide.objects.filter(name__icontains=place).order_by('name').first()
            if existing:
                cards.append({
                    'name': existing.name,
                    'country': existing.country,
                    'cover_image': existing.cover_image,
                    'url': reverse('destination_detail', args=[existing.id]),
                    'is_dynamic': False,
                })
            else:
                cards.append({
                    'name': place,
                    'country': search_phrase.title(),
                    'cover_image': f"https://source.unsplash.com/featured/?{quote(place + ' travel')}",
                    'url': f"{reverse('dynamic_destination')}?q={quote_plus(place)}",
                    'is_dynamic': True,
                })

        return render(request, 'user/search_results.html', {
            'query': query,
            'is_continent': True,
            'continent_name': search_phrase.title(),
            'matches': cards,
        })

    query_filter = (
        Q(name__icontains=search_phrase) |
        Q(country__icontains=search_phrase) |
        Q(description__icontains=search_phrase)
    )

    for token in tokens:
        query_filter |= Q(name__icontains=token) | Q(country__icontains=token)

    matches = list(DestinationGuide.objects.filter(query_filter).order_by('name').distinct()[:12])

    exact_match = None
    for guide in matches:
        if guide.name.lower() == search_phrase:
            exact_match = guide
            break

    if exact_match:
        return redirect('destination_detail', guide_id=exact_match.id)

    if len(matches) == 1:
        return redirect('destination_detail', guide_id=matches[0].id)

    if len(matches) > 1:
        return render(request, 'user/search_results.html', {
            'query': query,
            'is_continent': False,
            'matches': [
                {
                    'name': item.name,
                    'country': item.country,
                    'cover_image': item.cover_image,
                    'url': reverse('destination_detail', args=[item.id]),
                    'is_dynamic': item.is_dynamic,
                }
                for item in matches
            ],
        })

    return redirect(f"{reverse('dynamic_destination')}?q={quote_plus(query)}")


@require_http_methods(["POST"])
def suggest_destination(request):
    """Persist destination suggestions when guide is unavailable."""
    destination_name = request.POST.get('destination_name', '').strip()
    notes = request.POST.get('notes', '').strip()
    contact_email = request.POST.get('contact_email', '').strip()

    if not destination_name:
        messages.error(request, "Please enter a destination name.")
        return redirect('home')

    normalized = re.sub(r'\s+', ' ', destination_name.lower()).strip()[:120]

    if DestinationGuide.objects.filter(name__iexact=destination_name).exists():
        guide = DestinationGuide.objects.filter(name__iexact=destination_name).first()
        if guide:
            return redirect('destination_detail', guide_id=guide.id)

    suggestion, created = DestinationSuggestion.objects.get_or_create(
        normalized_name=normalized,
        status='new',
        defaults={
            'name': destination_name[:120],
            'requested_by': request.user if request.user.is_authenticated else None,
            'contact_email': contact_email,
            'notes': notes[:300],
        }
    )

    if not created and request.user.is_authenticated and suggestion.requested_by is None:
        suggestion.requested_by = request.user
        suggestion.save(update_fields=['requested_by'])

    messages.success(request, f"Thanks! '{destination_name}' has been added to our guide suggestion list.")
    return redirect(f"{reverse('destination_search')}?q={quote_plus(destination_name)}")


def destination_detail(request, guide_id):
    """Detailed destination page for discovery and partner conversion CTA."""
    destination = get_object_or_404(DestinationGuide, id=guide_id)

    gallery_items = _ensure_gallery_for_destination(destination)
    attractions = _ensure_attractions_for_destination(destination)

    map_query = quote_plus(f"{destination.name}, {destination.country}")

    context = {
        'destination': destination,
        'gallery_items': gallery_items,
        'attractions': attractions,
        'map_query': map_query,
        'gallery_images': [item.image_url for item in gallery_items],
        'images_missing': not bool(gallery_items),
        'attractions_missing': not bool(attractions),
    }
    return render(request, 'user/destination_detail.html', context)


def dynamic_destination(request):
    """Generate destination guide dynamically from APIs and cache to database."""
    query = request.GET.get('q', '').strip()
    if not query:
        return render(request, 'user/no_result.html', {
            'searched_query': query,
            'popular_searches': POPULAR_SEARCHES,
            'error_message': 'No destination query provided.',
        })

    cleaned_query, _ = _clean_destination_query(query)
    destination_name = (cleaned_query or query).title()

    existing = DestinationGuide.objects.filter(name__iexact=destination_name).order_by('name').first()
    if existing:
        return redirect('destination_detail', guide_id=existing.id)

    wiki_data = _fetch_wikipedia_summary(destination_name)
    images = _fetch_unsplash_images(destination_name, count=3)

    description = wiki_data.get('description') or f"{destination_name} is a promising travel destination with culture, food, and memorable local experiences."
    country_guess = wiki_data.get('country_guess', '')
    country = 'Global Destination'
    if ',' in country_guess:
        country = country_guess.split(',')[-1].strip().title()
    elif country_guess:
        country = country_guess.title()

    tourist_spots = _generate_default_tourist_spots(destination_name)
    best_time = _get_best_time_hint(destination_name, country)
    budget = _get_estimated_budget(destination_name, country)
    cover_image = wiki_data.get('thumbnail') or (images[0] if images else '')

    if not description and not cover_image:
        return render(request, 'user/no_result.html', {
            'searched_query': query,
            'popular_searches': POPULAR_SEARCHES,
            'error_message': 'We could not fetch destination data right now. Please try another query.',
        })

    guide, _ = DestinationGuide.objects.update_or_create(
        name=destination_name,
        country=country,
        defaults={
            'description': description,
            'best_time': best_time,
            'avg_budget': budget,
            'cover_image': cover_image,
            'tourist_spots': tourist_spots,
            'image_gallery': images,
            'is_dynamic': True,
            'data_source': 'Wikipedia + Unsplash',
        }
    )

    _ensure_gallery_for_destination(guide)
    _ensure_attractions_for_destination(guide)

    return redirect('destination_detail', guide_id=guide.id)


def destination_autocomplete(request):
    """Autocomplete endpoint for destination search input."""
    query = request.GET.get('q', '').strip().lower()
    suggestions = []

    if query:
        db_suggestions = list(
            DestinationGuide.objects.filter(
                Q(name__icontains=query) | Q(country__icontains=query)
            ).values_list('name', flat=True).distinct()[:8]
        )
        suggestions.extend(db_suggestions)

        for item in POPULAR_SEARCHES:
            if query in item.lower() and item not in suggestions:
                suggestions.append(item)
    else:
        suggestions = POPULAR_SEARCHES[:8]

    return JsonResponse({'suggestions': suggestions[:10], 'popular': POPULAR_SEARCHES[:8]})


def no_result(request):
    query = request.GET.get('q', '').strip()
    return render(request, 'user/no_result.html', {
        'searched_query': query,
        'popular_searches': POPULAR_SEARCHES,
        'error_message': 'No matching destination found yet. Try another place or suggest one.',
    })


@login_required(login_url='/login/')
def partner_profile(request, user_id):
    """View another user's travel profile"""
    partner_user = get_object_or_404(User, id=user_id)
    
    if partner_user == request.user:
        return redirect('setup_profile')
    
    try:
        partner_profile = partner_user.travel_profile
    except TravelProfile.DoesNotExist:
        return redirect('discover')
    
    if not partner_profile.is_visible:
        return redirect('discover')
    
    # Check if there's an existing request
    existing_request = TravelRequest.objects.filter(
        Q(sender=request.user, receiver=partner_user) |
        Q(sender=partner_user, receiver=request.user)
    ).exclude(status='cancelled').first()
    
    # Get reviews
    reviews = TravelReview.objects.filter(to_user=partner_user).select_related('from_user')[:5]
    
    # Get all destinations for the form dropdown
    destinations = TravelDestination.objects.all().order_by('name')
    
    context = {
        'partner_profile': partner_profile,
        'partner_user': partner_user,
        'existing_request': existing_request,
        'reviews': reviews,
        'destinations': destinations,
    }
    return render(request, 'user/partner_profile.html', context)


@login_required(login_url='/login/')
@require_http_methods(["POST"])
def send_travel_request(request, user_id):
    """Send a travel request to another user"""
    receiver = get_object_or_404(User, id=user_id)
    
    if receiver == request.user:
        return redirect('discover')
    
    try:
        receiver_profile = receiver.travel_profile
    except TravelProfile.DoesNotExist:
        return redirect('discover')
    
    # Check for existing request
    existing = TravelRequest.objects.filter(
        Q(sender=request.user, receiver=receiver) |
        Q(sender=receiver, receiver=request.user)
    ).exclude(status='cancelled').exists()
    
    if existing:
        return redirect('partner_profile', user_id=user_id)
    
    try:
        # DEBUG: Print incoming data
        print("\n=== SEND_TRAVEL_REQUEST DEBUG ===")
        print(f"Sender: {request.user}")
        print(f"Receiver: {receiver}")
        print(f"POST Data: {request.POST.dict()}")
        
        # Create request
        message = request.POST.get('message', '').strip()
        trip_destination_id = request.POST.get('trip_destination')  # Should be ID or empty
        trip_date_from = request.POST.get('trip_date_from')
        trip_date_to = request.POST.get('trip_date_to')
        
        print(f"trip_destination_id: {trip_destination_id} (type: {type(trip_destination_id)})")
        print(f"trip_date_from: {trip_date_from}")
        print(f"trip_date_to: {trip_date_to}")
        
        # Validate trip_destination_id if provided
        if trip_destination_id:
            try:
                trip_destination_id = int(trip_destination_id)
                # Verify destination exists
                TravelDestination.objects.get(id=trip_destination_id)
            except (ValueError, TypeError):
                print(f"ERROR: Invalid trip_destination_id: {trip_destination_id}")
                trip_destination_id = None
            except TravelDestination.DoesNotExist:
                print(f"ERROR: Destination not found: {trip_destination_id}")
                trip_destination_id = None
        else:
            trip_destination_id = None
        
        travel_req = TravelRequest(
            sender=request.user,
            receiver=receiver,
            message=message,
            trip_destination_id=trip_destination_id,
            trip_date_from=trip_date_from or None,
            trip_date_to=trip_date_to or None,
        )
        travel_req.full_clean()
        travel_req.save()
        
        print(f"Travel request created successfully. ID: {travel_req.id}")
        print("=== END DEBUG ===")
        
        return redirect('partner_profile', user_id=user_id)

    except ValidationError as e:
        if hasattr(e, 'message_dict'):
            for field_name, field_errors in e.message_dict.items():
                messages.error(request, f"{field_name}: {', '.join(field_errors)}")
        else:
            messages.error(request, "; ".join(e.messages))
        return redirect('partner_profile', user_id=user_id)
    
    except Exception as e:
        print(f"ERROR in send_travel_request: {str(e)}")
        import traceback
        print(traceback.format_exc())
        return redirect('partner_profile', user_id=user_id)


@login_required(login_url='/login/')
@require_http_methods(["POST"])
def block_user(request, user_id):
    """Block a user from interacting"""
    target = get_object_or_404(User, id=user_id)
    if target == request.user:
        return redirect('partner_profile', user_id=user_id)
    Block.objects.get_or_create(blocker=request.user, blocked=target)
    # Optionally cancel existing requests
    TravelRequest.objects.filter(
        Q(sender=request.user, receiver=target) | Q(sender=target, receiver=request.user)
    ).update(status='cancelled')
    return redirect('discover')


@login_required(login_url='/login/')
@require_http_methods(["POST"])
def report_user(request, user_id):
    """Report a user for moderation"""
    target = get_object_or_404(User, id=user_id)
    reason = request.POST.get('reason', 'Inappropriate behavior').strip()
    details = request.POST.get('details', '').strip()
    report = Report(reporter=request.user, reported=target, reason=reason, details=details)
    try:
        report.full_clean()
        report.save()
    except ValidationError as e:
        if hasattr(e, 'message_dict'):
            for field_name, field_errors in e.message_dict.items():
                messages.error(request, f"{field_name}: {', '.join(field_errors)}")
        else:
            messages.error(request, "; ".join(e.messages))
    return redirect('partner_profile', user_id=user_id)


@login_required(login_url='/login/')
@require_http_methods(["POST"])
def add_shortlist(request, user_id):
    target = get_object_or_404(User, id=user_id)
    if target != request.user:
        Shortlist.objects.get_or_create(user=request.user, target=target)
    return redirect('partner_profile', user_id=user_id)


@login_required(login_url='/login/')
@require_http_methods(["POST"])
def remove_shortlist(request, user_id):
    target = get_object_or_404(User, id=user_id)
    Shortlist.objects.filter(user=request.user, target=target).delete()
    return redirect('view_shortlist')


@login_required(login_url='/login/')
def view_shortlist(request):
    items = Shortlist.objects.filter(user=request.user).select_related('target__travel_profile')
    context = {'items': items}
    return render(request, 'user/view_shortlist.html', context)


@login_required(login_url='/login/')
@require_http_methods(["POST"])
def send_message(request, user_id):
    """Send a simple in-app message — allowed only after mutual acceptance"""
    target = get_object_or_404(User, id=user_id)
    # Ensure accepted request exists
    accepted = TravelRequest.objects.filter(
        (Q(sender=request.user, receiver=target) | Q(sender=target, receiver=request.user)),
        status='accepted'
    ).first()
    if not accepted:
        return redirect('partner_profile', user_id=user_id)

    content = request.POST.get('content', '').strip()
    if content:
        message_obj = Message(sender=request.user, receiver=target, travel_request=accepted, content=content)
        try:
            message_obj.full_clean()
            message_obj.save()
        except ValidationError as e:
            if hasattr(e, 'message_dict'):
                for field_name, field_errors in e.message_dict.items():
                    messages.error(request, f"{field_name}: {', '.join(field_errors)}")
            else:
                messages.error(request, "; ".join(e.messages))

    return redirect('partner_profile', user_id=user_id)


@login_required(login_url='/login/')
def view_requests(request):
    """View all travel requests (sent and received)"""
    
    # Received requests (pending)
    received_pending = TravelRequest.objects.filter(
        receiver=request.user,
        status='pending'
    ).select_related('sender__travel_profile').order_by('-sent_at')
    
    # Sent requests
    sent_requests = TravelRequest.objects.filter(
        sender=request.user
    ).exclude(status='cancelled').select_related('receiver__travel_profile').order_by('-sent_at')
    
    # Accepted (both directions)
    accepted_requests = TravelRequest.objects.filter(
        Q(sender=request.user) | Q(receiver=request.user),
        status='accepted'
    ).select_related('sender__travel_profile', 'receiver__travel_profile').order_by('-responded_at')
    
    context = {
        'received_pending': received_pending,
        'sent_requests': sent_requests,
        'accepted_requests': accepted_requests,
    }
    return render(request, 'user/view_requests_enhanced.html', context)


@login_required(login_url='/login/')
@require_http_methods(["POST"])
def respond_request(request, request_id):
    """Accept or reject a travel request"""
    travel_req = get_object_or_404(TravelRequest, id=request_id, receiver=request.user)
    
    action = request.POST.get('action')  # 'accept' or 'reject'
    response_message = request.POST.get('response_message', '')
    
    if action == 'accept':
        travel_req.status = 'accepted'
    elif action == 'reject':
        travel_req.status = 'rejected'
        travel_req.response_message = response_message.strip()
    
    travel_req.responded_at = timezone.now()
    try:
        travel_req.full_clean()
        travel_req.save()
    except ValidationError as e:
        if hasattr(e, 'message_dict'):
            for field_name, field_errors in e.message_dict.items():
                messages.error(request, f"{field_name}: {', '.join(field_errors)}")
        else:
            messages.error(request, "; ".join(e.messages))
    
    return redirect('view_requests')


@login_required(login_url='/login/')
def accepted_partners(request):
    """View and manage accepted partners"""
    
    # Get all accepted requests (both directions)
    accepted_reqs = TravelRequest.objects.filter(
        Q(sender=request.user) | Q(receiver=request.user),
        status='accepted'
    ).select_related('sender__travel_profile', 'receiver__travel_profile').order_by('-responded_at')
    
    # Prepare partner list with trip info
    partners = []
    for req in accepted_reqs:
        partner_user = req.receiver if req.sender == request.user else req.sender
        
        # Check if review already given
        review_given = TravelReview.objects.filter(
            from_user=request.user,
            to_user=partner_user
        ).exists()
        
        partners.append({
            'request': req,
            'partner_user': partner_user,
            'partner_profile': partner_user.travel_profile,
            'review_given': review_given,
        })
    
    context = {
        'partners': partners,
    }
    return render(request, 'user/accepted_partners.html', context)


@login_required(login_url='/login/')
def leave_review(request, user_id):
    """Leave a review for a travel partner"""
    partner_user = get_object_or_404(User, id=user_id)
    
    # Check if they actually traveled together
    trip_request = TravelRequest.objects.filter(
        Q(sender=request.user, receiver=partner_user) |
        Q(sender=partner_user, receiver=request.user),
        status='accepted'
    ).first()
    
    if not trip_request:
        return redirect('accepted_partners')
    
    # Check if already reviewed
    existing_review = TravelReview.objects.filter(
        from_user=request.user,
        to_user=partner_user
    ).first()
    
    if request.method == "POST":
        rating = int(request.POST.get('rating', 5))
        comment = request.POST.get('comment', '').strip()
        
        try:
            if existing_review:
                existing_review.rating = rating
                existing_review.comment = comment
                existing_review.full_clean()
                existing_review.save()
            else:
                review = TravelReview(
                    from_user=request.user,
                    to_user=partner_user,
                    trip_request=trip_request,
                    rating=rating,
                    comment=comment
                )
                review.full_clean()
                review.save()
        except ValidationError as e:
            if hasattr(e, 'message_dict'):
                for field_name, field_errors in e.message_dict.items():
                    messages.error(request, f"{field_name}: {', '.join(field_errors)}")
            else:
                messages.error(request, "; ".join(e.messages))
            return redirect('leave_review', user_id=user_id)
        
        # Update partner's overall rating
        all_reviews = TravelReview.objects.filter(to_user=partner_user)
        if all_reviews.exists():
            avg_rating = sum(r.rating for r in all_reviews) / all_reviews.count()
            partner_profile = partner_user.travel_profile
            partner_profile.traveler_rating = avg_rating
            partner_profile.review_count = all_reviews.count()
            partner_profile.save()
        
        return redirect('accepted_partners')
    
    context = {
        'partner_user': partner_user,
        'existing_review': existing_review,
    }
    return render(request, 'user/leave_review.html', context)

