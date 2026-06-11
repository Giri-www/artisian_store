"""
Context processors for products app.
Injects navigation categories into every template context.
"""
from django.conf import settings
from django.core.cache import cache

from .models import Category


def categories(request):
    """Inject top-level categories for navigation mega-menu."""
    cache_key = settings.CACHE_KEY_NAV_CATEGORIES
    nav_categories = cache.get(cache_key)

    if nav_categories is None:
        nav_categories = list(
            Category.objects.filter(is_active=True, parent__isnull=True)
            .prefetch_related('children')
            .order_by('order', 'name')
        )
        cache.set(cache_key, nav_categories, 60 * 60)  # 1 hour

    return {'nav_categories': nav_categories}
