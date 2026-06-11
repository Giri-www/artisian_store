"""
Context processors for products app.
Injects navigation categories and active promo banner into every template context.
"""
from django.conf import settings
from django.core.cache import cache
from django.db.models import Q
from django.utils import timezone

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


def promo_banner(request):
    """Inject the currently active promotional banner (if any)."""
    CACHE_KEY = 'promo_banner_active'
    banner = cache.get(CACHE_KEY)

    if banner is None:
        from .models import PromoBanner
        today = timezone.now().date()
        qs = PromoBanner.objects.filter(is_active=True)
        # Respect date range if set
        qs = qs.filter(
            Q(start_date__isnull=True) | Q(start_date__lte=today),
            Q(end_date__isnull=True)   | Q(end_date__gte=today),
        )
        banner = qs.first()
        # Cache for 5 minutes; the banner's save() busts this key on change
        cache.set(CACHE_KEY, banner or False, 60 * 5)

    # `False` is the "no banner" sentinel stored in cache
    return {'promo_banner': banner if banner else None}
