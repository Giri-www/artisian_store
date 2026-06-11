from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _

from .models import User, Address


class AddressInline(admin.TabularInline):
    model = Address
    extra = 0
    fields = ['label', 'full_name', 'city', 'state', 'pincode', 'is_default']
    readonly_fields = ['created_at']


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['username', 'phone', 'email', 'first_name', 'last_name', 'is_verified', 'is_staff', 'created_at']
    list_filter = ['is_verified', 'is_staff', 'is_superuser', 'is_active']
    search_fields = ['phone', 'email', 'first_name', 'last_name', 'username']
    ordering = ['-created_at']
    inlines = [AddressInline]

    fieldsets = BaseUserAdmin.fieldsets + (
        (_('Profile'), {
            'fields': ('phone', 'avatar', 'date_of_birth', 'is_verified', 'referral_code', 'referred_by')
        }),
    )

    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        (_('Profile'), {
            'fields': ('phone', 'email', 'first_name', 'last_name')
        }),
    )


@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = ['user', 'full_name', 'city', 'state', 'pincode', 'is_default']
    list_filter = ['state', 'label', 'is_default']
    search_fields = ['user__phone', 'user__email', 'full_name', 'city', 'pincode']
    raw_id_fields = ['user']
