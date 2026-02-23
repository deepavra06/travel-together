# ============================================================================
# CORRECTED & PRODUCTION-READY TravelProfile Model
# ============================================================================

from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator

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

    # ==================== CORE FIELDS ====================
    user = models.OneToOneField(
        User, 
        on_delete=models.CASCADE, 
        related_name='travel_profile',
        primary_key=True,  # ✅ Ensures 1:1 relationship
        verbose_name='User'
    )
    
    # ==================== PROFILE VISIBILITY ====================
    profile_picture = models.ImageField(
        upload_to='profile_pics/',
        blank=True,  # ✅ CORRECTED
        null=True,   # ✅ CORRECTED
        verbose_name='Profile Picture',
        help_text='Upload a clear, friendly photo (JPG/PNG, max 5MB)'
    )
    bio = models.TextField(
        max_length=500,
        blank=True,  # ✅ CORRECTED
        null=True,   # ✅ CORRECTED
        verbose_name='Bio',
        help_text='Your travel story (max 500 chars)'
    )
    
    # ==================== TRAVEL PREFERENCES ====================
    primary_destination = models.ForeignKey(
        'TravelDestination',  # String reference for flexibility
        on_delete=models.SET_NULL,
        null=True,
        blank=True,  # ✅ CORRECTED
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
        blank=True,  # ✅ CORRECTED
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
        blank=True,  # ✅ CORRECTED
        null=True,   # ✅ CORRECTED
        verbose_name='Gender'
    )
    
    languages = models.CharField(
        max_length=200,
        blank=True,  # ✅ CORRECTED
        null=True,   # ✅ CORRECTED
        verbose_name='Languages',
        help_text='e.g., English, Spanish, French'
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
            bool(self.bio and self.bio.strip()),              # Has text
            bool(self.primary_destination_id),                # FK assigned
            bool(self.age and self.age > 0),                 # Valid age
            bool(self.gender),                                # Selected
            bool(self.languages and self.languages.strip()),  # Has text
            bool(self.profile_picture and str(self.profile_picture)),  # File exists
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
            info_parts.append(self.get_gender_display()[:1])  # Just first letter
        if self.primary_destination:
            info_parts.append(str(self.primary_destination))
        return " • ".join(info_parts) if info_parts else "Incomplete profile"
    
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
        
        # DEBUG: Log save operation
        print(f"[TravelProfile.save] Saving profile for user: {self.user.username}")
        print(f"  - Completeness: {self.calculate_profile_completeness()}%")
        print(f"  - Profile Complete: {self.profile_complete}")
        
        super().save(*args, **kwargs)
