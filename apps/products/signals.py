"""
Product signals: update FTS vector, invalidate caches on product changes.
"""
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.core.cache import cache
from django.conf import settings


@receiver(post_save, sender='products.Product')
def on_product_save(sender, instance, created, **kwargs):
    """Trigger FTS re-index and cache invalidation on product save."""
    from apps.products.tasks import update_product_search_index
    update_product_search_index.delay(instance.pk)

    # Invalidate product-specific cache
    cache.delete(f'product_detail_{instance.slug}')

    # Invalidate listing caches if active status changed
    cache.delete(settings.CACHE_KEY_FEATURED_PRODUCTS)
    cache.delete(settings.CACHE_KEY_HOME_NEW_ARRIVALS)
    cache.delete(f'category_products_{instance.category_id}')


@receiver(post_save, sender='products.ProductImage')
@receiver(post_delete, sender='products.ProductImage')
def on_product_image_change(sender, instance, **kwargs):
    """Bust product listing caches when any image is uploaded or deleted."""
    cache.delete(settings.CACHE_KEY_FEATURED_PRODUCTS)
    cache.delete(settings.CACHE_KEY_HOME_NEW_ARRIVALS)
    cache.delete(f'product_detail_{instance.product.slug}')


@receiver(post_save, sender='products.Category')
@receiver(post_delete, sender='products.Category')
def on_category_change(sender, instance, **kwargs):
    """Invalidate navigation cache when categories change."""
    cache.delete(settings.CACHE_KEY_NAV_CATEGORIES)


@receiver(post_save, sender='products.PromoBanner')
def on_banner_change(sender, instance, **kwargs):
    """Bust the promo banner cache whenever a banner is saved."""
    cache.delete('promo_banner_active')
