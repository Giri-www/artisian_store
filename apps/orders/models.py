"""
Orders models: Cart, CartItem, Coupon, Order, OrderItem.
"""
from decimal import Decimal
from django.db import models
from django.utils.translation import gettext_lazy as _


class Cart(models.Model):
    """
    Supports both logged-in and guest carts.
    Guest carts use session_key; user carts use user FK.
    Merge guest cart into user cart on login.
    """
    user = models.OneToOneField(
        'accounts.User', null=True, blank=True,
        on_delete=models.CASCADE, related_name='cart'
    )
    session_key = models.CharField(max_length=40, blank=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('cart')
        verbose_name_plural = _('carts')

    def __str__(self):
        if self.user:
            return f'Cart of {self.user}'
        return f'Guest cart ({self.session_key[:8]})'

    @property
    def item_count(self):
        return sum(item.quantity for item in self.items.all())

    def get_subtotal(self):
        return sum(item.get_total_price() for item in self.items.select_related('product', 'variant'))

    def get_gst_amount(self, subtotal=None):
        if subtotal is None:
            subtotal = self.get_subtotal()
        total_gst = Decimal('0')
        for item in self.items.select_related('product'):
            item_total = item.get_total_price()
            gst_rate = item.product.gst_rate / Decimal('100')
            # GST is included in price; extract it
            gst_amount = item_total - (item_total / (1 + gst_rate))
            total_gst += gst_amount
        return total_gst.quantize(Decimal('0.01'))

    def get_shipping_charge(self):
        from django.conf import settings
        subtotal = self.get_subtotal()
        if subtotal >= settings.FREE_SHIPPING_THRESHOLD:
            return Decimal('0')
        return settings.DEFAULT_SHIPPING_CHARGE

    def get_total(self, discount=Decimal('0')):
        subtotal = self.get_subtotal()
        shipping = self.get_shipping_charge()
        return max(Decimal('0'), subtotal - discount + shipping)


class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE)
    variant = models.ForeignKey(
        'products.ProductVariant', null=True, blank=True,
        on_delete=models.CASCADE
    )
    quantity = models.PositiveIntegerField(default=1)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('cart item')
        verbose_name_plural = _('cart items')
        unique_together = [('cart', 'product', 'variant')]

    def __str__(self):
        return f'{self.quantity}x {self.product.name}'

    def get_unit_price(self):
        if self.variant:
            return self.variant.effective_price
        return self.product.sale_price

    def get_total_price(self):
        return self.get_unit_price() * self.quantity


class Coupon(models.Model):
    """Discount coupons with usage limits and expiry."""
    DISCOUNT_TYPES = [
        ('PERCENT', _('Percentage')),
        ('FLAT', _('Flat Amount')),
    ]

    code = models.CharField(max_length=20, unique=True, db_index=True)
    description = models.CharField(max_length=200, blank=True)
    discount_type = models.CharField(max_length=10, choices=DISCOUNT_TYPES)
    value = models.DecimalField(max_digits=10, decimal_places=2)
    min_order_value = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0'))
    max_discount = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True,
        help_text=_('Maximum discount cap for percentage coupons.')
    )
    valid_from = models.DateTimeField()
    valid_until = models.DateTimeField()
    usage_limit = models.PositiveIntegerField(null=True, blank=True, help_text=_('Total allowed uses. Leave blank for unlimited.'))
    per_user_limit = models.PositiveIntegerField(default=1)
    used_count = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('coupon')
        verbose_name_plural = _('coupons')

    def __str__(self):
        return f'{self.code} ({self.discount_type})'

    def is_valid(self, now=None):
        from django.utils import timezone
        if now is None:
            now = timezone.now()
        if not self.is_active:
            return False, _('Coupon is inactive.')
        if now < self.valid_from:
            return False, _('Coupon is not yet active.')
        if now > self.valid_until:
            return False, _('Coupon has expired.')
        if self.usage_limit and self.used_count >= self.usage_limit:
            return False, _('Coupon usage limit reached.')
        return True, ''

    def calculate_discount(self, subtotal: Decimal) -> Decimal:
        """Calculate discount amount for given subtotal."""
        if self.discount_type == 'PERCENT':
            discount = (subtotal * self.value / Decimal('100')).quantize(Decimal('0.01'))
            if self.max_discount:
                discount = min(discount, self.max_discount)
        else:
            discount = self.value
        return min(discount, subtotal)  # Never discount more than subtotal


class Order(models.Model):
    """Order model with full status tracking and GST split."""
    STATUS_CHOICES = [
        ('PENDING', _('Pending')),
        ('CONFIRMED', _('Confirmed')),
        ('PROCESSING', _('Processing')),
        ('SHIPPED', _('Shipped')),
        ('OUT_FOR_DELIVERY', _('Out for Delivery')),
        ('DELIVERED', _('Delivered')),
        ('CANCELLED', _('Cancelled')),
        ('RETURN_REQUESTED', _('Return Requested')),
        ('RETURNED', _('Returned')),
        ('REFUNDED', _('Refunded')),
    ]

    order_number = models.CharField(max_length=20, unique=True)  # AB-2024-000001
    user = models.ForeignKey(
        'accounts.User', on_delete=models.PROTECT,
        related_name='orders'
    )
    status = models.CharField(max_length=25, choices=STATUS_CHOICES, default='PENDING', db_index=True)

    # Address snapshots (not FK — address may change after order)
    shipping_address = models.JSONField(_('shipping address'))
    billing_address = models.JSONField(_('billing address'))

    # Pricing
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0'))
    shipping_charge = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('0'))

    # GST split (CGST+SGST for intrastate, IGST for interstate)
    cgst_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0'))
    sgst_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0'))
    igst_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0'))
    gst_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0'))

    total = models.DecimalField(max_digits=12, decimal_places=2)

    coupon_code = models.CharField(max_length=20, blank=True)
    notes = models.TextField(blank=True)

    # Shiprocket
    shiprocket_order_id = models.CharField(max_length=50, blank=True)
    awb_number = models.CharField(max_length=50, blank=True)
    courier_name = models.CharField(max_length=100, blank=True)
    tracking_url = models.URLField(blank=True)
    estimated_delivery = models.DateField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('order')
        verbose_name_plural = _('orders')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['status']),
            models.Index(fields=['order_number']),
        ]

    def __str__(self):
        return self.order_number

    def get_absolute_url(self):
        from django.urls import reverse
        return reverse('orders:order_detail', kwargs={'order_number': self.order_number})

    @property
    def is_cancellable(self):
        return self.status in ('PENDING', 'CONFIRMED')

    @property
    def is_returnable(self):
        return self.status == 'DELIVERED'

    def get_status_display_class(self):
        """Return CSS class for status badge."""
        status_map = {
            'PENDING': 'status-pending',
            'CONFIRMED': 'status-confirmed',
            'PROCESSING': 'status-processing',
            'SHIPPED': 'status-shipped',
            'OUT_FOR_DELIVERY': 'status-shipped',
            'DELIVERED': 'status-delivered',
            'CANCELLED': 'status-cancelled',
            'RETURN_REQUESTED': 'status-returned',
            'RETURNED': 'status-returned',
            'REFUNDED': 'status-refunded',
        }
        return status_map.get(self.status, '')


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('products.Product', on_delete=models.PROTECT)
    variant = models.ForeignKey(
        'products.ProductVariant', null=True, blank=True,
        on_delete=models.SET_NULL
    )
    # Snapshots (product details may change after order)
    product_name = models.CharField(max_length=300)
    product_sku = models.CharField(max_length=50)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    total_price = models.DecimalField(max_digits=12, decimal_places=2)
    gst_rate = models.DecimalField(max_digits=4, decimal_places=2)

    class Meta:
        verbose_name = _('order item')
        verbose_name_plural = _('order items')

    def __str__(self):
        return f'{self.quantity}x {self.product_name} in {self.order.order_number}'
