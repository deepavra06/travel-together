from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.urls import reverse

# Legacy models (kept for migration compatibility, can be deprecated later)
class TravelGroup(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_groups')
    group_name = models.CharField(max_length=100)
    destination = models.CharField(max_length=100)
    description = models.TextField()
    is_private = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def get_member_count(self):
        return self.groupmember_set.count()

    def __str__(self):
        return self.group_name


class GroupMember(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='joined_groups')
    group = models.ForeignKey(TravelGroup, on_delete=models.CASCADE)
    status = models.CharField(
        max_length=10,
        choices=[
            ('Pending', 'Pending'),
            ('Approved', 'Approved'),
            ('Rejected', 'Rejected'),
            ('Blocked', 'Blocked')
        ],
        default='Pending'
    )
    joined_at = models.DateTimeField(auto_now_add=True)


# ============ NEW MODELS FOR TRAVEL MATCHING PLATFORM ============

class TravelDestination(models.Model):
    """Reference data for popular travel destinations"""
    name = models.CharField(max_length=100, unique=True)
    region = models.CharField(
        max_length=50,
        choices=[
            ('Asia', 'Asia'),
            ('Europe', 'Europe'),
            ('Americas', 'Americas'),
            ('Africa', 'Africa'),
            ('Oceania', 'Oceania'),
        ]
    )
    description = models.TextField(blank=True)
    best_season = models.CharField(max_length=100, blank=True, help_text="e.g., March-May")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.region})"


class DestinationGuide(models.Model):
    """Rich destination guide content for destination discovery pages."""
    name = models.CharField(max_length=120, db_index=True)
    country = models.CharField(max_length=120, db_index=True)
    description = models.TextField()
    best_time = models.CharField(max_length=200)
    avg_budget = models.CharField(max_length=200, help_text="e.g., ₹2,000-₹4,500 per day")
    cover_image = models.URLField(max_length=500, blank=True)
    image_gallery = models.JSONField(default=list, blank=True)
    tourist_spots = models.JSONField(default=list, blank=True)
    is_dynamic = models.BooleanField(default=False)
    data_source = models.CharField(max_length=120, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        unique_together = ('name', 'country')
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['country']),
        ]

    def __str__(self):
        return f"{self.name}, {self.country}"

    def get_absolute_url(self):
        return reverse('destination_detail', args=[self.id])


class Attraction(models.Model):
    """Attractions for a destination, shown as cards in destination detail pages."""
    destination = models.ForeignKey(DestinationGuide, on_delete=models.CASCADE, related_name='attractions')
    name = models.CharField(max_length=150)
    short_description = models.CharField(max_length=300, blank=True)
    image_url = models.URLField(max_length=500, blank=True)
    map_query = models.CharField(max_length=300, blank=True)
    sort_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['sort_order', 'name']
        unique_together = ('destination', 'name')

    def __str__(self):
        return f"{self.name} ({self.destination.name})"


class ImageGallery(models.Model):
    """Destination image gallery items, cached from APIs or curated manually."""
    destination = models.ForeignKey(DestinationGuide, on_delete=models.CASCADE, related_name='gallery_items')
    image_url = models.URLField(max_length=500)
    alt_text = models.CharField(max_length=180, blank=True)
    source = models.CharField(max_length=80, blank=True)
    sort_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['sort_order', 'id']

    def __str__(self):
        return f"Image for {self.destination.name}"


class DestinationSuggestion(models.Model):
    """User suggestions for destinations not yet available in guides."""
    STATUS_CHOICES = [
        ('new', 'New'),
        ('reviewed', 'Reviewed'),
        ('added', 'Added to Guides'),
    ]

    name = models.CharField(max_length=120, db_index=True)
    normalized_name = models.CharField(max_length=120, db_index=True)
    requested_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='destination_suggestions',
    )
    contact_email = models.EmailField(blank=True)
    notes = models.CharField(max_length=300, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['normalized_name', 'status']),
        ]

    def __str__(self):
        return f"{self.name} ({self.status})"


class TravelProfile(models.Model):
    """
    User's travel preferences and matching profile - CORRECTED VERSION
    
    KEY FIXES:
    ✅ All optional fields have blank=True, null=True
    ✅ OneToOne relation explicitly defined
    ✅ Safe defaults for all fields
    ✅ Profile completeness auto-calculated
    ✅ Helper method for display
    """
    
    TRAVEL_STYLE_CHOICES = [
        ('Adventure', 'Adventure - Hiking, extreme sports, outdoor activities'),
        ('Leisure', 'Leisure - Relaxation, beaches, sightseeing'),
        ('Budget', 'Budget - Backpacking, hostels, free activities'),
        ('Luxury', 'Luxury - 5-star hotels, fine dining, premium experiences'),
        ('Mixed', 'Mixed - Open to different styles'),
    ]
    
    BUDGET_CHOICES = [
        ('Budget', 'Budget - $10-30/day'),
        ('Mid-range', 'Mid-range - $30-100/day'),
        ('Premium', 'Premium - $100-200/day'),
        ('Luxury', 'Luxury - $200+/day'),
    ]
    
    DURATION_CHOICES = [
        ('1-3 days', '1-3 days'),
        ('4-7 days', '4-7 days'),
        ('1-4 weeks', '1-4 weeks'),
        ('1+ months', '1+ months'),
    ]
    
    PARTNER_PREFERENCE_CHOICES = [
        ('Solo', 'Looking to travel solo'),
        ('Group', 'Prefer traveling in groups'),
        ('Mixed', 'Open to solo or group travel'),
    ]

    QUIZ_Q1_CHOICES = [
        ('spontaneous', 'I love spontaneous plans'),
        ('planned', 'I prefer structured itineraries'),
    ]

    QUIZ_Q2_CHOICES = [
        ('adventure', 'Adventure and thrill activities'),
        ('comfort', 'Comfort and relaxed experiences'),
    ]

    QUIZ_Q3_CHOICES = [
        ('social', 'Meeting new people and group vibes'),
        ('solo', 'Quiet and independent travel moments'),
    ]

    QUIZ_Q4_CHOICES = [
        ('culture', 'Museums, history, and local culture'),
        ('nature', 'Nature, landscapes, and outdoors'),
    ]

    PERSONALITY_CHOICES = [
        ('Explorer', 'Explorer'),
        ('Planner', 'Planner'),
        ('Connector', 'Connector'),
        ('Cultural', 'Cultural'),
        ('Balanced', 'Balanced'),
    ]

    # ==================== CORE FIELDS ====================
    user = models.OneToOneField(
        User, 
        on_delete=models.CASCADE, 
        related_name='travel_profile',
        primary_key=True,
        verbose_name='User'
    )
    
    # ==================== PROFILE VISIBILITY ====================
    profile_picture = models.ImageField(
        upload_to='profile_pics/',
        blank=True,
        null=True,
        verbose_name='Profile Picture',
        help_text='Upload a clear, friendly photo (JPG/PNG, max 5MB)'
    )
    bio = models.TextField(
        max_length=500,
        blank=True,
        null=True,
        verbose_name='Bio',
        help_text='Your travel story (max 500 chars)'
    )
    
    # ==================== TRAVEL PREFERENCES ====================
    primary_destination = models.ForeignKey(
        'TravelDestination',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='travelers_primary',
        verbose_name='Primary Destination',
        help_text='Where do you want to travel NOW?'
    )
    
    travel_style = models.CharField(
        max_length=20,
        choices=TRAVEL_STYLE_CHOICES,
        default='Mixed',
        verbose_name='Travel Style'
    )
    
    budget_range = models.CharField(
        max_length=20,
        choices=BUDGET_CHOICES,
        default='Mid-range',
        verbose_name='Budget Range'
    )
    
    travel_duration = models.CharField(
        max_length=20,
        choices=DURATION_CHOICES,
        default='1-4 weeks',
        verbose_name='Trip Duration'
    )
    
    partner_preference = models.CharField(
        max_length=20,
        choices=PARTNER_PREFERENCE_CHOICES,
        default='Mixed',
        verbose_name='Partner Preference'
    )
    
    # ==================== DEMOGRAPHICS ====================
    age = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(18), MaxValueValidator(120)],
        verbose_name='Age'
    )
    
    gender = models.CharField(
        max_length=20,
        choices=[
            ('Male', 'Male'),
            ('Female', 'Female'),
            ('Other', 'Other'),
            ('Prefer not to say', 'Prefer not to say')
        ],
        blank=True,
        null=True,
        verbose_name='Gender'
    )
    
    languages = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        verbose_name='Languages',
        help_text='e.g., English, Spanish, French'
    )

    # ==================== PERSONALITY QUIZ ====================
    quiz_q1 = models.CharField(max_length=20, choices=QUIZ_Q1_CHOICES, blank=True, null=True)
    quiz_q2 = models.CharField(max_length=20, choices=QUIZ_Q2_CHOICES, blank=True, null=True)
    quiz_q3 = models.CharField(max_length=20, choices=QUIZ_Q3_CHOICES, blank=True, null=True)
    quiz_q4 = models.CharField(max_length=20, choices=QUIZ_Q4_CHOICES, blank=True, null=True)
    personality_type = models.CharField(
        max_length=20,
        choices=PERSONALITY_CHOICES,
        default='Balanced',
        verbose_name='Travel Personality'
    )
    
    # ==================== PROFILE STATS ====================
    traveler_rating = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=5.0,
        validators=[MinValueValidator(0), MaxValueValidator(5)],
        verbose_name='Traveler Rating'
    )
    
    review_count = models.PositiveIntegerField(
        default=0,
        verbose_name='Review Count'
    )
    
    profile_complete = models.BooleanField(
        default=False,
        verbose_name='Profile Complete',
        help_text='Auto-calculated: True if 60%+ fields filled'
    )
    
    # ==================== VISIBILITY CONTROLS ====================
    is_visible = models.BooleanField(
        default=True,
        verbose_name='Visible in Discovery',
        help_text='Show profile in discovery?'
    )
    
    show_to_matches_only = models.BooleanField(
        default=False,
        verbose_name='Show to Matches Only',
        help_text='Only show full profile to matched users'
    )
    
    hide_budget_until_accepted = models.BooleanField(
        default=True,
        verbose_name='Hide Budget Until Accepted',
        help_text='Hide budget info until request accepted'
    )
    
    available_for_travel = models.BooleanField(
        default=True,
        verbose_name='Available for Travel',
        help_text='Toggle availability for receiving travel requests'
    )
    
    # ==================== VERIFICATION ====================
    verified_email = models.BooleanField(
        default=False,
        verbose_name='Email Verified'
    )
    
    verified_profile = models.BooleanField(
        default=False,
        verbose_name='Profile Verified',
        help_text='Set when profile is complete and reviewed'
    )
    
    # ==================== TIMESTAMPS ====================
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Created At'
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Updated At'
    )

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Travel Profile'
        verbose_name_plural = 'Travel Profiles'
        indexes = [
            models.Index(fields=['is_visible', 'available_for_travel']),
            models.Index(fields=['primary_destination', 'travel_style']),
        ]

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username}'s Travel Profile"
    
    def calculate_profile_completeness(self):
        """
        ✅ CORRECTED: Safe calculation of profile completeness percentage
        
        Returns: int (0-100)
        
        Counts only meaningful fields:
        - bio (text content)
        - primary_destination (FK has value)
        - age (positive integer)
        - gender (not empty string)
        - languages (text content)
        - profile_picture (file exists)
        
        Total: 6 fields. Each filled = 16.67%
        """
        fields_to_check = [
            bool(self.bio and self.bio.strip()),
            bool(self.primary_destination_id),
            bool(self.age and self.age > 0),
            bool(self.gender),
            bool(self.languages and self.languages.strip()),
            bool(self.profile_picture and str(self.profile_picture)),
        ]
        
        # Calculate percentage
        completed_count = sum(fields_to_check)
        total_fields = len(fields_to_check)
        percentage = int((completed_count / total_fields) * 100) if total_fields > 0 else 0
        
        return percentage
    
    def is_profile_complete_enough(self, threshold=60):
        """Check if profile meets minimum completeness threshold"""
        return self.calculate_profile_completeness() >= threshold
    
    def get_profile_completeness_display(self):
        """Return formatted completeness for templates"""
        completeness = self.calculate_profile_completeness()
        return f"{completeness}%"
    
    def get_brief_info(self):
        """Return brief profile info for display"""
        info_parts = []
        if self.age:
            info_parts.append(f"{self.age} yrs")
        if self.gender:
            info_parts.append(self.get_gender_display()[:1])
        if self.primary_destination:
            info_parts.append(str(self.primary_destination))
        return " • ".join(info_parts) if info_parts else "Incomplete profile"

    def has_completed_personality_quiz(self):
        return bool(self.quiz_q1 and self.quiz_q2 and self.quiz_q3 and self.quiz_q4)

    def update_personality_from_quiz(self):
        """Compute and set personality_type from quiz answers."""
        if not self.has_completed_personality_quiz():
            self.personality_type = 'Balanced'
            return self.personality_type

        scores = {
            'Explorer': 0,
            'Planner': 0,
            'Connector': 0,
            'Cultural': 0,
        }

        if self.quiz_q1 == 'spontaneous':
            scores['Explorer'] += 2
            scores['Connector'] += 1
        elif self.quiz_q1 == 'planned':
            scores['Planner'] += 2
            scores['Cultural'] += 1

        if self.quiz_q2 == 'adventure':
            scores['Explorer'] += 2
        elif self.quiz_q2 == 'comfort':
            scores['Planner'] += 1
            scores['Cultural'] += 1

        if self.quiz_q3 == 'social':
            scores['Connector'] += 2
            scores['Explorer'] += 1
        elif self.quiz_q3 == 'solo':
            scores['Planner'] += 1
            scores['Cultural'] += 1

        if self.quiz_q4 == 'culture':
            scores['Cultural'] += 2
        elif self.quiz_q4 == 'nature':
            scores['Explorer'] += 1
            scores['Planner'] += 1

        max_score = max(scores.values())
        winners = [name for name, value in scores.items() if value == max_score]
        self.personality_type = winners[0] if len(winners) == 1 else 'Balanced'
        return self.personality_type

    def get_personality_badge_class(self):
        badge_map = {
            'Explorer': 'badge-success',
            'Planner': 'badge-primary',
            'Connector': 'badge-warning',
            'Cultural': 'badge-primary',
            'Balanced': 'badge-success',
        }
        return badge_map.get(self.personality_type, 'badge-primary')
    
    def save(self, *args, **kwargs):
        """
        ✅ CORRECTED: Auto-calculate and update profile_complete on save
        
        This ensures:
        - profile_complete is always accurate
        - No stale data
        - Database always reflects current state
        """
        # Auto-calculate completeness
        self.profile_complete = self.is_profile_complete_enough(threshold=60)
        self.update_personality_from_quiz()
        
        # DEBUG: Log save operation
        print(f"[TravelProfile.save] Saving profile for user: {self.user.username}")
        print(f"  - Completeness: {self.calculate_profile_completeness()}%")
        print(f"  - Profile Complete: {self.profile_complete}")
        
        super().save(*args, **kwargs)


class TravelRequest(models.Model):
    """Request to travel together (like matrimony interest)"""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
        ('cancelled', 'Cancelled'),
    ]

    sender = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='travel_requests_sent'
    )
    receiver = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='travel_requests_received'
    )
    
    # Trip details
    trip_destination = models.ForeignKey(TravelDestination, on_delete=models.SET_NULL, null=True)
    trip_date_from = models.DateField(blank=True, null=True)
    trip_date_to = models.DateField(blank=True, null=True)
    # Trip lifecycle status (Level 3)
    TRIP_STATUS_CHOICES = [
        ('planning', 'Planning'),
        ('confirmed', 'Confirmed'),
        ('completed', 'Completed'),
    ]
    trip_status = models.CharField(max_length=20, choices=TRIP_STATUS_CHOICES, default='planning')
    
    # Request content
    message = models.TextField(max_length=500, blank=True, help_text="Why do you want to travel together?")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    response_message = models.TextField(max_length=500, blank=True, help_text="Reason for rejection")
    
    sent_at = models.DateTimeField(auto_now_add=True)
    responded_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-sent_at']
        unique_together = ('sender', 'receiver')  # Only one pending/active request per pair

    def __str__(self):
        return f"{self.sender.username} → {self.receiver.username} ({self.status})"


class TravelAvailability(models.Model):
    """User availability windows for travel matching (Level 2)"""
    SEASON_CHOICES = [
        ('Winter', 'Winter'),
        ('Spring', 'Spring'),
        ('Summer', 'Summer'),
        ('Autumn', 'Autumn'),
        ('Flexible', 'Flexible')
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='availabilities')
    date_from = models.DateField()
    date_to = models.DateField()
    season = models.CharField(max_length=20, choices=SEASON_CHOICES, default='Flexible')
    note = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date_from']

    def __str__(self):
        return f"{self.user.username}: {self.date_from} → {self.date_to} ({self.season})"


class Block(models.Model):
    """Block relationship to prevent interactions (Level 1/3)"""
    blocker = models.ForeignKey(User, on_delete=models.CASCADE, related_name='blocks_made')
    blocked = models.ForeignKey(User, on_delete=models.CASCADE, related_name='blocks_received')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('blocker', 'blocked')

    def __str__(self):
        return f"{self.blocker.username} blocked {self.blocked.username}"


class Report(models.Model):
    """User reports for moderation (Level 1)"""
    REPORT_STATUS = [
        ('open', 'Open'),
        ('reviewed', 'Reviewed'),
        ('closed', 'Closed'),
    ]
    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reports_made')
    reported = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reports_received')
    reason = models.CharField(max_length=200)
    details = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=REPORT_STATUS, default='open')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Report: {self.reporter.username} → {self.reported.username} ({self.status})"


class Shortlist(models.Model):
    """Bookmark/shortlist profiles for later review (Level 2)"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='shortlists')
    target = models.ForeignKey(User, on_delete=models.CASCADE, related_name='shortlisted_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'target')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} shortlisted {self.target.username}"


class Message(models.Model):
    """Simple in-app messages (Level 3) — only text, after mutual acceptance."""
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='messages_sent')
    receiver = models.ForeignKey(User, on_delete=models.CASCADE, related_name='messages_received')
    travel_request = models.ForeignKey(TravelRequest, on_delete=models.CASCADE, related_name='messages', null=True, blank=True)
    content = models.TextField(max_length=1000)
    sent_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['sent_at']

    def __str__(self):
        return f"{self.sender.username} → {self.receiver.username} @ {self.sent_at}"


class TravelReview(models.Model):
    """Post-trip review and rating"""
    from_user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='reviews_given'
    )
    to_user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='reviews_received'
    )
    
    trip_request = models.ForeignKey(
        TravelRequest, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='reviews'
    )
    
    rating = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text="Rate from 1-5 stars"
    )
    comment = models.TextField(max_length=500, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('from_user', 'to_user')  # One review per pair

    def __str__(self):
        return f"{self.from_user.username} reviewed {self.to_user.username}: {self.rating}★"
