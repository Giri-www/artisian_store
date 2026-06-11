from django.contrib import admin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from .models import Category, Artisan, Product, ProductImage, ProductVariant, PromoBanner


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
    list_display = ['name', 'craft_type', 'city', 'state', 'years_of_experience', 'is_featured', 'is_verified', 'photo_preview']
    list_filter = ['state', 'is_featured', 'is_verified']
    search_fields = ['name', 'craft_type', 'city', 'state']
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ['is_featured', 'is_verified']
    readonly_fields = ['photo_preview']

    def photo_preview(self, obj):
        if obj.photo:
            return format_html('<img src="{}" height="50" width="50" style="border-radius:50%;object-fit:cover;">', obj.photo.url)
        return '—'
    photo_preview.short_description = _('Photo')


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


@admin.register(PromoBanner)
class PromoBannerAdmin(admin.ModelAdmin):
    list_display = ['title', 'theme', 'badge_text', 'discount_text', 'is_active', 'start_date', 'end_date', 'preview']
    list_filter = ['is_active', 'theme']
    list_editable = ['is_active', 'theme']
    search_fields = ['title', 'subtitle', 'badge_text']

    fieldsets = (
        (_('Content'), {
            'fields': ('badge_text', 'title', 'subtitle', 'discount_text', 'emoji', 'cta_text', 'cta_url')
        }),
        (_('Appearance'), {
            'fields': ('theme',)
        }),
        (_('Scheduling'), {
            'fields': ('is_active', 'start_date', 'end_date'),
            'description': _('Leave start/end blank for always-on. Setting is_active=True deactivates all other banners.')
        }),
    )

    def preview(self, obj):
        return format_html(
            '<span style="padding:3px 10px; border-radius:12px; font-size:11px; font-weight:600; '
            'background:{}; color:white;">{}</span>',
            obj.gradient, obj.title[:30]
        )
    preview.short_description = _('Preview')
