from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import Cart, CartItem, Coupon, Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ['product_name', 'product_sku', 'quantity', 'unit_price', 'total_price', 'gst_rate']
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_number', 'user', 'status', 'total', 'created_at', 'courier_name', 'awb_number']
    list_filter = ['status', 'created_at']
    search_fields = ['order_number', 'user__phone', 'user__email', 'awb_number']
    readonly_fields = ['order_number', 'user', 'shipping_address', 'billing_address',
                       'subtotal', 'discount_amount', 'shipping_charge', 'gst_amount', 'total', 'created_at']
    list_editable = ['status']
    inlines = [OrderItemInline]
    date_hierarchy = 'created_at'


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ['code', 'discount_type', 'value', 'min_order_value', 'valid_from', 'valid_until', 'used_count', 'is_active']
    list_filter = ['discount_type', 'is_active']
    search_fields = ['code']
    list_editable = ['is_active']
