"""
Products models: Category, Artisan, Product, ProductImage, ProductVariant.
"""
from django.conf import settings as _settings
from django.db import models

def _is_postgres():
    try:
        return 'postgresql' in _settings.DATABASES.get('default', {}).get('ENGINE', '')
    except Exception:
        return False

_POSTGRES = _is_postgres()

if _POSTGRES:
    from django.contrib.postgres.indexes import GinIndex
    from django.contrib.postgres.search import SearchVectorField
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from imagekit.models import ImageSpecField
from imagekit.processors import ResizeToFill, ResizeToFit


class Category(models.Model):
    """Hierarchical product category."""
    name = models.CharField(_('name'), max_length=100)
    slug = models.SlugField(unique=True)
    parent = models.ForeignKey(
        'self', null=True, blank=True,
        on_delete=models.SET_NULL, related_name='children',
        verbose_name=_('parent category')
    )
    image = models.ImageField(upload_to='categories/', blank=True)
    description = models.TextField(_('description'), blank=True)
    meta_title = models.CharField(max_length=200, blank=True)
    meta_description = models.TextField(blank=True)
    is_active = models.BooleanField(_('active'), default=True)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('category')
        verbose_name_plural = _('categories')
        ordering = ['order', 'name']

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('products:category', kwargs={'slug': self.slug})

    @property
    def is_root(self):
        return self.parent is None

    def get_ancestors(self):
        """Return list of ancestor categories from root to parent."""
        ancestors = []
        parent = self.parent
        while parent:
            ancestors.insert(0, parent)
            parent = parent.parent
        return ancestors


class Artisan(models.Model):
    """Artisan / craftsperson profile."""
    name = models.CharField(_('name'), max_length=100)
    slug = models.SlugField(unique=True)
    photo = models.ImageField(upload_to='artisans/', blank=True)
    bio = models.TextField(_('biography'))
    state = models.CharField(_('state'), max_length=100)
    city = models.CharField(_('city'), max_length=100)
    craft_type = models.CharField(_('craft type'), max_length=200)
    years_of_experience = models.PositiveIntegerField(_('years of experience'), default=0)
    is_featured = models.BooleanField(_('featured'), default=False)
    is_verified = models.BooleanField(_('verified'), default=False)
    awards = models.TextField(_('awards & recognition'), blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('artisan')
        verbose_name_plural = _('artisans')
        ordering = ['name']

    def __str__(self):
        return f'{self.name} – {self.craft_type}, {self.city}'

    def get_absolute_url(self):
        return reverse('products:artisan', kwargs={'slug': self.slug})


class Product(models.Model):
    """
    Core product model with full support for GST, variants, SEO, and FTS.
    """
    STATUS = [
        ('DRAFT', _('Draft')),
        ('ACTIVE', _('Active')),
        ('ARCHIVED', _('Archived')),
    ]

    name = models.CharField(_('name'), max_length=300)
    slug = models.SlugField(unique=True, max_length=320)
    sku = models.CharField(_('SKU'), max_length=50, unique=True)
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT,
        related_name='products', verbose_name=_('category')
    )
    artisan = models.ForeignKey(
        Artisan, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='products',
        verbose_name=_('artisan')
    )

    # Descriptions
    short_description = models.TextField(_('short description'), max_length=500)
    description = models.TextField(_('description'))
    story = models.TextField(_('artisan story'), blank=True)

    # Pricing (always Decimal, never float)
    original_price = models.DecimalField(_('original price'), max_digits=10, decimal_places=2)
    sale_price = models.DecimalField(_('sale price'), max_digits=10, decimal_places=2)
    cost_price = models.DecimalField(_('cost price'), max_digits=10, decimal_places=2, default=0)

    # GST
    gst_rate = models.DecimalField(_('GST rate (%)'), max_digits=4, decimal_places=2, default=5.0)
    hsn_code = models.CharField(_('HSN code'), max_length=10, blank=True)

    # Inventory
    stock = models.PositiveIntegerField(_('stock'), default=0)
    low_stock_threshold = models.PositiveIntegerField(_('low stock threshold'), default=5)
    weight_grams = models.PositiveIntegerField(_('weight (grams)'), default=500)

    # Attributes
    material = models.CharField(_('material'), max_length=200, blank=True)
    dimensions = models.CharField(_('dimensions'), max_length=200, blank=True)
    origin_state = models.CharField(_('origin state'), max_length=100, blank=True)
    care_instructions = models.TextField(_('care instructions'), blank=True)
    colour = models.CharField(_('colour'), max_length=100, blank=True)
    occasion = models.CharField(_('occasion'), max_length=200, blank=True)

    # Flags
    is_featured = models.BooleanField(_('featured'), default=False)
    is_new = models.BooleanField(_('new arrival'), default=False)
    is_bestseller = models.BooleanField(_('bestseller'), default=False)
    status = models.CharField(max_length=10, choices=STATUS, default='DRAFT', db_index=True)

    # SEO
    meta_title = models.CharField(max_length=200, blank=True)
    meta_description = models.TextField(blank=True)

    # Denormalized for performance (updated via signals)
    avg_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    review_count = models.PositiveIntegerField(default=0)
    sold_count = models.PositiveIntegerField(default=0)

    # Full-text search vector (PostgreSQL only; TextField for SQLite)
    search_vector = (SearchVectorField(null=True, blank=True) if _POSTGRES
                     else models.TextField(null=True, blank=True))

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('product')
        verbose_name_plural = _('products')
        indexes = [
            *([GinIndex(fields=['search_vector'])] if _POSTGRES else [models.Index(fields=['search_vector'])]),
            models.Index(fields=['status', 'category']),
            models.Index(fields=['slug']),
            models.Index(fields=['-created_at']),
            models.Index(fields=['-sold_count']),
            models.Index(fields=['is_featured', 'status']),
            models.Index(fields=['is_new', 'status']),
        ]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('products:product_detail', kwargs={'slug': self.slug})

    @property
    def is_in_stock(self):
        return self.stock > 0

    @property
    def is_low_stock(self):
        return 0 < self.stock <= self.low_stock_threshold

    @property
    def discount_percent(self):
        if self.original_price and self.original_price > self.sale_price:
            discount = ((self.original_price - self.sale_price) / self.original_price) * 100
            return int(discount)
        return 0

    @property
    def primary_image(self):
        return self.images.filter(is_primary=True).first() or self.images.first()

    @property
    def thumbnail_url(self):
        img = self.primary_image
        if img:
            try:
                return img.thumbnail.url
            except Exception:
                return img.image.url
        return ''

    def get_effective_price(self):
        """Return the price to charge (sale_price)."""
        return self.sale_price

    def get_gst_inclusive_price(self):
        """Return price including GST for display."""
        from decimal import Decimal
        multiplier = 1 + (self.gst_rate / Decimal('100'))
        return (self.sale_price * multiplier).quantize(Decimal('0.01'))


class ProductImage(models.Model):
    """Product images with auto-generated WebP thumbnails."""
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='products/original/')
    alt_text = models.CharField(max_length=200, blank=True)
    order = models.PositiveIntegerField(default=0)
    is_primary = models.BooleanField(default=False)

    # Auto-generated thumbnails (django-imagekit)
    thumbnail = ImageSpecField(
        source='image',
        processors=[ResizeToFill(400, 500)],
        format='WEBP',
        options={'quality': 85}
    )
    medium = ImageSpecField(
        source='image',
        processors=[ResizeToFit(800, 1000)],
        format='WEBP',
        options={'quality': 88}
    )
    large = ImageSpecField(
        source='image',
        processors=[ResizeToFit(1200, 1500)],
        format='WEBP',
        options={'quality': 90}
    )

    class Meta:
        verbose_name = _('product image')
        verbose_name_plural = _('product images')
        ordering = ['order']

    def __str__(self):
        return f'Image for {self.product.name} (order={self.order})'

    def save(self, *args, **kwargs):
        # Ensure only one primary image per product
        if self.is_primary:
            ProductImage.objects.filter(product=self.product, is_primary=True).exclude(pk=self.pk).update(is_primary=False)
        super().save(*args, **kwargs)


class PromoBanner(models.Model):
    """
    Admin-managed promotional banner shown site-wide.
    Only one banner is active at a time (enforced in save).
    """
    THEME_CHOICES = [
        ('festive',  'Festive — Gold & Terra'),
        ('summer',   'Summer — Teal & Amber'),
        ('monsoon',  'Monsoon — Blue & Indigo'),
        ('winter',   'Winter — Deep Brown & Gold'),
        ('sale',     'Sale — Red & Orange'),
    ]

    badge_text    = models.CharField(_('badge text'), max_length=100, default='Limited Time Offer')
    title         = models.CharField(_('title'), max_length=200)
    subtitle      = models.TextField(_('subtitle'), max_length=500)
    cta_text      = models.CharField(_('CTA button text'), max_length=100, default='Shop Now')
    cta_url       = models.CharField(_('CTA URL'), max_length=500, default='/search/?sale=1')
    emoji         = models.CharField(_('decorative emoji'), max_length=10, default='🪔')
    discount_text = models.CharField(_('discount label (e.g. UP TO 40% OFF)'), max_length=50, blank=True)
    theme         = models.CharField(_('colour theme'), max_length=20, choices=THEME_CHOICES, default='festive')
    is_active     = models.BooleanField(_('active'), default=False)
    start_date    = models.DateField(_('start date'), null=True, blank=True)
    end_date      = models.DateField(_('end date'), null=True, blank=True)
    created_at    = models.DateTimeField(auto_now_add=True)

    THEME_GRADIENTS = {
        'festive': 'linear-gradient(135deg, #D4AF37 0%, #C65D3B 60%, #A64A2A 100%)',
        'summer':  'linear-gradient(135deg, #0D9488 0%, #D97706 80%)',
        'monsoon': 'linear-gradient(135deg, #1E40AF 0%, #4338CA 60%, #312E81 100%)',
        'winter':  'linear-gradient(135deg, #1A0E08 0%, #4A342A 60%, #D4AF37 100%)',
        'sale':    'linear-gradient(135deg, #DC2626 0%, #EA580C 60%, #C2410C 100%)',
    }

    class Meta:
        verbose_name = _('promo banner')
        verbose_name_plural = _('promo banners')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.title} ({"active" if self.is_active else "inactive"})'

    @property
    def gradient(self):
        return self.THEME_GRADIENTS.get(self.theme, self.THEME_GRADIENTS['festive'])

    def save(self, *args, **kwargs):
        # Deactivate all other banners when this one is activated
        if self.is_active:
            PromoBanner.objects.exclude(pk=self.pk).update(is_active=False)
        super().save(*args, **kwargs)
        from django.core.cache import cache
        cache.delete('promo_banner_active')


class ProductVariant(models.Model):
    """
    Product variant (e.g., Red - Large).
    Attributes stored as JSON: {"color": "Red", "size": "L"}.
    """
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='variants')
    name = models.CharField(_('variant name'), max_length=100)
    sku = models.CharField(_('SKU'), max_length=50, unique=True)
    price_modifier = models.DecimalField(
        _('price modifier'), max_digits=8, decimal_places=2, default=0,
        help_text=_('Add or subtract from base price. Use negative for discount.')
    )
    stock = models.PositiveIntegerField(_('stock'), default=0)
    attributes = models.JSONField(_('attributes'), default=dict)  # {"color": "Red", "size": "L"}
    is_active = models.BooleanField(_('active'), default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('product variant')
        verbose_name_plural = _('product variants')

    def __str__(self):
        return f'{self.product.name} – {self.name}'

    @property
    def effective_price(self):
        return self.product.sale_price + self.price_modifier

    @property
    def is_in_stock(self):
        return self.stock > 0
