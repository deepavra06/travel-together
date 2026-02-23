"""
Matching algorithm for finding compatible travel partners
"""
from django.db.models import Q
from .models import TravelProfile, TravelRequest, TravelAvailability, Block


def compatible_travel_styles(style1, style2):
    """
    Check if two travel styles are compatible.
    Mixed is compatible with everything.
    """
    if style1 == style2:
        return True
    if style1 == "Mixed" or style2 == "Mixed":
        return True
    return False


def compatible_budgets(budget1, budget2):
    """
    Check if two budget ranges are compatible.
    Some budgets clash (e.g., Budget + Luxury = NO)
    """
    if budget1 == budget2:
        return True
    
    # Flexible middle grounds
    flexible_pairs = {
        ('Mid-range', 'Premium'),
        ('Mid-range', 'Budget'),
        ('Premium', 'Luxury'),
    }
    
    pair = tuple(sorted([budget1, budget2]))
    return pair in flexible_pairs or pair == (budget1, budget2)


def personality_compatibility(profile1, profile2):
    """Return personality compatibility points and explanation."""
    p1 = profile1.personality_type or 'Balanced'
    p2 = profile2.personality_type or 'Balanced'

    if p1 == p2:
        return 10, f"🧠 Same travel personality: {p1}"
    if p1 == 'Balanced' or p2 == 'Balanced':
        return 8, "🧠 Balanced personality complement"

    compatible_pairs = {
        ('Explorer', 'Connector'),
        ('Planner', 'Cultural'),
    }
    normalized = tuple(sorted([p1, p2]))
    if normalized in compatible_pairs:
        return 6, "🧠 Complementary travel personalities"

    return 2, "🧠 Different personality styles"


def calculate_compatibility(user1_profile, user2_profile):
    """
    Calculate compatibility score between two travel profiles.
    Returns: (score: 0-100, reasons: list of explanation strings)
    """
    score = 0
    reasons = []
    
    # 1. DESTINATION MATCH (30 points) - PRIMARY FACTOR
    if user1_profile.primary_destination and user2_profile.primary_destination:
        if user1_profile.primary_destination == user2_profile.primary_destination:
            score += 30
            reasons.append(f"🌍 Same destination: {user1_profile.primary_destination.name}")
    
    # 2. TRAVEL STYLE MATCH (25 points)
    if compatible_travel_styles(user1_profile.travel_style, user2_profile.travel_style):
        if user1_profile.travel_style == user2_profile.travel_style:
            score += 25
            reasons.append(f"🎒 Same travel style: {user1_profile.travel_style}")
        else:
            score += 15
            reasons.append("🎒 Complementary travel styles")
    
    # 3. BUDGET ALIGNMENT (25 points)
    if compatible_budgets(user1_profile.budget_range, user2_profile.budget_range):
        score += 25
        reasons.append(f"💰 Compatible budgets")
    
    # 4. TRIP DURATION MATCH (15 points)
    if user1_profile.travel_duration == user2_profile.travel_duration:
        score += 15
        reasons.append(f"📅 Same duration: {user1_profile.travel_duration}")
    
    # 5. PERSONALITY ALIGNMENT (10 points)
    personality_points, personality_reason = personality_compatibility(user1_profile, user2_profile)
    score += personality_points
    reasons.append(personality_reason)

    # 6. PARTNER PREFERENCE BONUS (5 points)
    if (user1_profile.partner_preference == "Mixed" or 
        user2_profile.partner_preference == "Mixed" or
        user1_profile.partner_preference == user2_profile.partner_preference):
        score += 5
        reasons.append("✓ Open to travel companions")

    # 7. AVAILABILITY BONUS (optional)
    try:
        avail1 = TravelAvailability.objects.filter(user=user1_profile.user).first()
        avail2 = TravelAvailability.objects.filter(user=user2_profile.user).first()
        if avail1 and avail2:
            # check date overlap
            if (avail1.date_from <= avail2.date_to) and (avail2.date_from <= avail1.date_to):
                score += 10
                reasons.append("📆 Matching availability dates")
            else:
                # check season compatibility (Flexible matches everything)
                if avail1.season == 'Flexible' or avail2.season == 'Flexible' or avail1.season == avail2.season:
                    score += 5
                    reasons.append("📆 Compatible travel season")
    except Exception:
        # Fail-safe: don't penalize if availability data missing
        pass
    return score, reasons


def get_suggested_partners(user, limit=10):
    """
    Get suggested travel partners for a user.
    
    Logic:
    1. Filter out: own profile, already requested (sent/received), rejected requests
    2. Prioritize: same destination + same style + compatible budget
    3. Score all candidates and return top N with score >= 50
    
    Returns: list of dicts with {profile, score, reasons}
    """
    try:
        user_profile = user.travel_profile
    except TravelProfile.DoesNotExist:
        return []  # User has no travel profile yet
    
    if not user_profile.is_visible or not user_profile.primary_destination:
        return []  # Profile not visible or incomplete
    
    # Get all users to exclude
    excluded_users = {user.id}
    
    # Exclude users with pending/accepted/rejected requests
    previous_requests = TravelRequest.objects.filter(
        Q(sender=user) | Q(receiver=user)
    ).exclude(status='cancelled').values_list('sender_id', 'receiver_id')
    
    for sender_id, receiver_id in previous_requests:
        excluded_users.add(sender_id)
        excluded_users.add(receiver_id)

    # Exclude users who are blocked or blocking current user
    blocked_pairs = Block.objects.filter(
        Q(blocker=user) | Q(blocked=user)
    ).values_list('blocker_id', 'blocked_id')
    for b, bl in blocked_pairs:
        excluded_users.add(b)
        excluded_users.add(bl)
    
    # Get candidates: same destination + visible profiles
    candidates = TravelProfile.objects.filter(
        primary_destination=user_profile.primary_destination,
        is_visible=True
    ).exclude(
        user_id__in=excluded_users
    ).select_related('user', 'primary_destination')
    
    # Score each candidate
    matches = []
    for profile in candidates:
        # Respect availability toggle
        if not profile.available_for_travel:
            continue
        # Respect if profile set to show only to matches: we still can score but hide details elsewhere
        score, reasons = calculate_compatibility(user_profile, profile)
        if score >= 50:  # Only show decent matches
            matches.append({
                'profile': profile,
                'user': profile.user,
                'score': score,
                'reasons': reasons
            })
    
    # Sort by score descending, then by profile creation date (newer first)
    matches = sorted(
        matches, 
        key=lambda x: (-x['score'], -x['profile'].id)
    )
    
    return matches[:limit]


def get_request_status_summary(user):
    """
    Get summary of all travel requests for a user's dashboard.
    Returns dict with request counts and recent requests.
    """
    sent = TravelRequest.objects.filter(sender=user)
    received = TravelRequest.objects.filter(receiver=user)
    
    return {
        'sent_pending': sent.filter(status='pending').count(),
        'sent_accepted': sent.filter(status='accepted').count(),
        'sent_rejected': sent.filter(status='rejected').count(),
        'received_pending': received.filter(status='pending').count(),
        'received_requests': received.filter(status='pending').select_related('sender', 'sender__travel_profile').order_by('-sent_at'),
        'accepted_partners': TravelRequest.objects.filter(
            Q(sender=user) | Q(receiver=user),
            status='accepted'
        ).select_related('sender__travel_profile', 'receiver__travel_profile')
    }
