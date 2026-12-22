from django.contrib import admin
from .models import Property, Enquiry, UserProfile, EmailOTP


@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'property_type',
        'locality',
        'rent',
        'owner',
        'approval_status',
        'is_active',
    )

    list_filter = (
        'approval_status',
        'property_type',
        'is_active',
    )

    search_fields = (
        'name',
        'locality',
        'owner__username',
    )

    readonly_fields = ('owner',)

    list_per_page = 25


@admin.register(Enquiry)
class EnquiryAdmin(admin.ModelAdmin):
    list_display = (
        'property',
        'name',
        'phone',
        'user',
        'created_at',
    )

    search_fields = (
        'name',
        'phone',
        'property__name',
    )

    list_filter = ('created_at',)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = (
        'user',
        'role',
        'is_email_verified',
    )

    list_filter = (
        'role',
        'is_email_verified',
    )

    search_fields = ('user__username', 'user__email')


@admin.register(EmailOTP)
class EmailOTPAdmin(admin.ModelAdmin):
    list_display = (
        'user',
        'created_at',
        'expires_at',
        'attempts',
    )

    search_fields = ('user__username',)
    readonly_fields = (
        'user',
        'otp_hash',
        'created_at',
        'expires_at',
        'attempts',
    )