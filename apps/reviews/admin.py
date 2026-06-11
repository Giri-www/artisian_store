from django.contrib import admin
from .models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['product', 'user', 'rating', 'title', 'is_verified_purchase', 'is_approved', 'created_at']
    list_filter = ['rating', 'is_verified_purchase', 'is_approved']
    search_fields = ['product__name', 'user__phone', 'user__email', 'title']
    list_editable = ['is_approved']
    raw_id_fields = ['product', 'user', 'order_item']
