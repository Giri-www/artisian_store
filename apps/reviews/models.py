"""Reviews model."""
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _


class Review(models.Model):
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='reviews')
    order_item = models.ForeignKey(
        'orders.OrderItem', null=True, blank=True,
        on_delete=models.SET_NULL
    )
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    title = models.CharField(max_length=120, blank=True)
    body = models.TextField(blank=True)
    is_verified_purchase = models.BooleanField(default=False)
    is_approved = models.BooleanField(default=True)
    helpful_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('review')
        verbose_name_plural = _('reviews')
        unique_together = [('product', 'user')]
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.rating}★ by {self.user} on {self.product.name}'

    def save(self, *args, **kwargs):
        import bleach
        if self.body:
            self.body = bleach.clean(self.body, tags=[], strip=True)
        if self.title:
            self.title = bleach.clean(self.title, tags=[], strip=True)
        super().save(*args, **kwargs)
        # Update product rating stats
        _update_product_rating(self.product)


def _update_product_rating(product):
    from django.db.models import Avg, Count
    from apps.products.models import Product
    stats = Review.objects.filter(product=product, is_approved=True).aggregate(
        avg=Avg('rating'), count=Count('id')
    )
    Product.objects.filter(pk=product.pk).update(
        avg_rating=stats['avg'] or 0,
        review_count=stats['count'] or 0,
    )
