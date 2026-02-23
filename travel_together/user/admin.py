from django.contrib import admin
from .models import (
    TravelGroup, GroupMember, 
    TravelDestination, TravelProfile, TravelRequest, TravelReview, DestinationGuide, DestinationSuggestion,
    Attraction, ImageGallery
)
from .models import TravelAvailability, Block, Report, Shortlist, Message

# Legacy models
@admin.register(TravelGroup)
class TravelGroupAdmin(admin.ModelAdmin):
    list_display = ('id', 'group_name', 'destination', 'is_private')

@admin.register(GroupMember)
class GroupMemberAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'group', 'status')


# New matching platform models
@admin.register(TravelDestination)
class TravelDestinationAdmin(admin.ModelAdmin):
    list_display = ('name', 'region', 'best_season')
    list_filter = ('region',)
    search_fields = ('name',)


@admin.register(DestinationGuide)
class DestinationGuideAdmin(admin.ModelAdmin):
    list_display = ('name', 'country', 'is_dynamic', 'data_source', 'best_time', 'avg_budget', 'created_at')
    list_filter = ('country', 'is_dynamic', 'created_at')
    search_fields = ('name', 'country', 'description')


@admin.register(DestinationSuggestion)
class DestinationSuggestionAdmin(admin.ModelAdmin):
    list_display = ('name', 'status', 'requested_by', 'contact_email', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('name', 'normalized_name', 'contact_email', 'notes')


@admin.register(Attraction)
class AttractionAdmin(admin.ModelAdmin):
    list_display = ('name', 'destination', 'sort_order', 'created_at')
    list_filter = ('destination', 'created_at')
    search_fields = ('name', 'short_description', 'destination__name')


@admin.register(ImageGallery)
class ImageGalleryAdmin(admin.ModelAdmin):
    list_display = ('destination', 'source', 'sort_order', 'created_at')
    list_filter = ('source', 'created_at')
    search_fields = ('destination__name', 'alt_text', 'image_url')


@admin.register(TravelProfile)
class TravelProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'primary_destination', 'travel_style', 'personality_type', 'budget_range', 'traveler_rating', 'profile_complete')
    list_filter = ('travel_style', 'personality_type', 'budget_range', 'travel_duration', 'is_visible')
    search_fields = ('user__username', 'user__email', 'bio')
    readonly_fields = ('traveler_rating', 'review_count', 'created_at', 'updated_at')
    fieldsets = (
        ('User & Status', {
            'fields': ('user', 'profile_complete', 'is_visible')
        }),
        ('Profile Info', {
            'fields': ('bio', 'profile_picture', 'age', 'gender', 'languages')
        }),
        ('Travel Preferences', {
            'fields': ('primary_destination', 'travel_style', 'budget_range', 'travel_duration', 'partner_preference')
        }),
        ('Personality Quiz', {
            'fields': ('quiz_q1', 'quiz_q2', 'quiz_q3', 'quiz_q4', 'personality_type')
        }),
        ('Stats', {
            'fields': ('traveler_rating', 'review_count', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )


@admin.register(TravelRequest)
class TravelRequestAdmin(admin.ModelAdmin):
    list_display = ('sender', 'receiver', 'trip_destination', 'status', 'sent_at')
    list_filter = ('status', 'sent_at')
    search_fields = ('sender__username', 'receiver__username')
    readonly_fields = ('sent_at', 'responded_at')
    fieldsets = (
        ('Request', {
            'fields': ('sender', 'receiver', 'status')
        }),
        ('Trip Details', {
            'fields': ('trip_destination', 'trip_date_from', 'trip_date_to')
        }),
        ('Messages', {
            'fields': ('message', 'response_message'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('sent_at', 'responded_at'),
            'classes': ('collapse',)
        })
    )


@admin.register(TravelReview)
class TravelReviewAdmin(admin.ModelAdmin):
    list_display = ('from_user', 'to_user', 'rating', 'created_at')
    list_filter = ('rating', 'created_at')
    search_fields = ('from_user__username', 'to_user__username')
    readonly_fields = ('created_at',)


@admin.register(TravelAvailability)
class TravelAvailabilityAdmin(admin.ModelAdmin):
    list_display = ('user', 'date_from', 'date_to', 'season')
    list_filter = ('season',)
    search_fields = ('user__username',)


@admin.register(Block)
class BlockAdmin(admin.ModelAdmin):
    list_display = ('blocker', 'blocked', 'created_at')
    search_fields = ('blocker__username', 'blocked__username')


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ('reporter', 'reported', 'reason', 'status', 'created_at')
    list_filter = ('status',)
    search_fields = ('reporter__username', 'reported__username', 'reason')


@admin.register(Shortlist)
class ShortlistAdmin(admin.ModelAdmin):
    list_display = ('user', 'target', 'created_at')
    search_fields = ('user__username', 'target__username')


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('sender', 'receiver', 'sent_at')
    search_fields = ('sender__username', 'receiver__username', 'content')

