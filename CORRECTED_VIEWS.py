# ============================================================================
# CORRECTED setup_profile & discover VIEWS
# ============================================================================

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import TravelProfile, TravelDestination, TravelRequest
from .matching import get_suggested_partners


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
        print(f"✓ Found existing profile for user: {request.user.username} (ID: {profile.id})")
    except TravelProfile.DoesNotExist:
        # Create new profile if doesn't exist
        profile = TravelProfile.objects.create(user=request.user)
        print(f"✓ Created NEW profile for user: {request.user.username} (ID: {profile.id})")
    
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
            
            print("="*60)
            print("✓ SETUP_PROFILE POST SUCCESS\n")
            
            # Success message
            messages.success(request, f"Profile saved! Completeness: {completeness_after}%")
            
            # Redirect to discover
            return redirect('discover')
        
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
        print(f"  ✓ User has profile (ID: {user_profile.id})")
        print(f"    Completeness: {user_profile.calculate_profile_completeness()}%")
    except TravelProfile.DoesNotExist:
        print(f"  ✗ User has NO profile - redirecting to setup")
        messages.warning(request, "Please complete your profile first to see matches!")
        return redirect('setup_profile')
    
    # ==================== STEP 2: GET SUGGESTED PARTNERS ====================
    try:
        suggested_partners = get_suggested_partners(request.user, limit=12)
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
    }
    
    print(f"  ✓ Discover context ready\n")
    
    return render(request, 'user/discover.html', context)
