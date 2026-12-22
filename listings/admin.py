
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

    list_editable = ('approval_status', 'is_active')


admin.site.register(Enquiry)
admin.site.register(UserProfile)
admin.site.register(EmailOTP)
