from django.contrib import admin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from .models import Category, Artisan, Product, ProductImage, ProductVariant


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = ['image', 'alt_text', 'order', 'is_primary', 'image_preview']
    readonly_fields = ['image_preview']

    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" height="60" style="border-radius:4px;">', obj.image.url)
        return '-'
    image_preview.short_description = _('Preview')


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 0
    fields = ['name', 'sku', 'price_modifier', 'stock', 'attributes', 'is_active']


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'parent', 'is_active', 'order', 'product_count']
    list_filter = ['is_active', 'parent']
    search_fields = ['name', 'slug']
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ['order', 'is_active']

    def product_count(self, obj):
        return obj.products.filter(status='ACTIVE').count()
    product_count.short_description = _('Active Products')


@admin.register(Artisan)
class ArtisanAdmin(admin.ModelAdmin):
    list_display = ['name', 'craft_type', 'city', 'state', 'years_of_experience', 'is_featured']
    list_filter = ['state', 'is_featured']
    search_fields = ['name', 'craft_type', 'city', 'state']
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ['is_featured']


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'sku', 'category', 'artisan', 'sale_price',
        'stock', 'status', 'is_featured', 'is_new', 'avg_rating', 'sold_count'
    ]
    list_filter = ['status', 'is_featured', 'is_new', 'is_bestseller', 'category']
    search_fields = ['name', 'sku', 'short_description']
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ['status', 'is_featured', 'is_new']
    raw_id_fields = ['category', 'artisan']
    inlines = [ProductImageInline, ProductVariantInline]
    readonly_fields = ['avg_rating', 'review_count', 'sold_count', 'created_at', 'updated_at']
    save_on_top = True

    fieldsets = (
        (_('Basic Info'), {
            'fields': ('name', 'slug', 'sku', 'status', 'category', 'artisan')
        }),
        (_('Descriptions'), {
            'fields': ('short_description', 'description', 'story')
        }),
        (_('Pricing'), {
            'fields': ('original_price', 'sale_price', 'cost_price', 'gst_rate', 'hsn_code')
        }),
        (_('Inventory'), {
            'fields': ('stock', 'low_stock_threshold', 'weight_grams')
        }),
        (_('Attributes'), {
            'fields': ('material', 'dimensions', 'origin_state', 'colour', 'occasion', 'care_instructions'),
            'classes': ('collapse',)
        }),
        (_('Flags'), {
            'fields': ('is_featured', 'is_new', 'is_bestseller')
        }),
        (_('SEO'), {
            'fields': ('meta_title', 'meta_description'),
            'classes': ('collapse',)
        }),
        (_('Stats'), {
            'fields': ('avg_rating', 'review_count', 'sold_count', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('category', 'artisan')
