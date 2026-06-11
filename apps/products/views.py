"""
Storefront views: homepage, category listing, product detail, artisan pages.
"""
import logging
from decimal import Decimal

from django.conf import settings
from django.core.cache import cache
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db.models import Prefetch, Q
from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404
from django.db import models
from django.views.decorators.cache import cache_page
from django.views.decorators.vary import vary_on_headers

from .models import Category, Artisan, Product, ProductImage

logger = logging.getLogger(__name__)


def get_featured_products():
    """Cached featured product list."""
    cache_key = settings.CACHE_KEY_FEATURED_PRODUCTS
    products = cache.get(cache_key)
    if products is None:
        products = list(
            Product.objects.filter(is_featured=True, status='ACTIVE')
            .select_related('category')
            .prefetch_related(
                Prefetch('images', queryset=ProductImage.objects.order_by('-is_primary', 'order'))
            )
            .only(
                'id', 'name', 'slug', 'sale_price', 'original_price',
                'avg_rating', 'review_count', 'is_new', 'stock',
                'low_stock_threshold', 'category', 'category__name'
            )[:12]
        )
        cache.set(cache_key, products, 60 * 5)
    return products


def get_new_arrivals():
    """Cached new arrivals list."""
    cache_key = settings.CACHE_KEY_HOME_NEW_ARRIVALS
    products = cache.get(cache_key)
    if products is None:
        products = list(
            Product.objects.filter(is_new=True, status='ACTIVE')
            .select_related('category')
            .prefetch_related(
                Prefetch('images', queryset=ProductImage.objects.order_by('-is_primary', 'order'))
            )
            .order_by('-created_at')[:12]
        )
        cache.set(cache_key, products, 60 * 5)
    return products


def homepage(request):
    """Homepage with featured products, categories, artisans."""
    featured_products = get_featured_products()
    new_arrivals = get_new_arrivals()
    featured_artisans = Artisan.objects.filter(is_featured=True)[:3]
    bestsellers = list(
        Product.objects.filter(is_bestseller=True, status='ACTIVE')
        .select_related('category')
        .prefetch_related(Prefetch('images', queryset=ProductImage.objects.order_by('-is_primary', 'order')))
        .order_by('-sold_count')[:8]
    )

    return render(request, 'pages/home.html', {
        'featured_products': featured_products,
        'new_arrivals': new_arrivals,
        'featured_artisans': featured_artisans,
        'bestsellers': bestsellers,
    })


def category_list(request, slug):
    """Category / collection page with filters."""
    category = get_object_or_404(Category, slug=slug, is_active=True)

    # Build queryset
    products = Product.objects.filter(
        status='ACTIVE',
        category=category
    ).select_related('category', 'artisan').prefetch_related(
        Prefetch('images', queryset=ProductImage.objects.order_by('-is_primary', 'order'))
    )

    # Filters
    price_min = request.GET.get('price_min')
    price_max = request.GET.get('price_max')
    material = request.GET.get('material')
    origin_state = request.GET.get('state')
    colour = request.GET.get('colour')
    rating = request.GET.get('rating')

    if price_min:
        try:
            products = products.filter(sale_price__gte=Decimal(price_min))
        except Exception:
            pass
    if price_max:
        try:
            products = products.filter(sale_price__lte=Decimal(price_max))
        except Exception:
            pass
    if material:
        products = products.filter(material__icontains=material)
    if origin_state:
        products = products.filter(origin_state__icontains=origin_state)
    if colour:
        products = products.filter(colour__icontains=colour)
    if rating:
        try:
            products = products.filter(avg_rating__gte=Decimal(rating))
        except Exception:
            pass

    # Sorting
    sort = request.GET.get('sort', 'relevance')
    sort_map = {
        'relevance': '-sold_count',
        'newest': '-created_at',
        'price_asc': 'sale_price',
        'price_desc': '-sale_price',
        'rating': '-avg_rating',
    }
    products = products.order_by(sort_map.get(sort, '-sold_count'))

    # Pagination
    paginator = Paginator(products, settings.PRODUCTS_PER_PAGE)
    page = request.GET.get('page', 1)
    try:
        products_page = paginator.page(page)
    except (PageNotAnInteger, EmptyPage):
        products_page = paginator.page(1)

    # Active filters for display
    active_filters = {k: v for k, v in request.GET.items()
                      if k in ('price_min', 'price_max', 'material', 'state', 'colour', 'rating') and v}

    if request.headers.get('HX-Request'):
        return render(request, 'components/product_grid.html', {
            'products': products_page,
            'active_filters': active_filters,
        })

    # Unique filter values for sidebar
    all_materials = (
        Product.objects.filter(status='ACTIVE', category=category)
        .exclude(material='')
        .values_list('material', flat=True)
        .distinct()
        .order_by('material')
    )
    all_states = (
        Product.objects.filter(status='ACTIVE', category=category)
        .exclude(origin_state='')
        .values_list('origin_state', flat=True)
        .distinct()
        .order_by('origin_state')
    )

    return render(request, 'pages/category.html', {
        'category': category,
        'products': products_page,
        'sort': sort,
        'active_filters': active_filters,
        'all_materials': all_materials,
        'all_states': all_states,
        'total_count': paginator.count,
    })


def product_detail(request, slug):
    """Product detail page."""
    product = get_object_or_404(
        Product.objects.select_related('category', 'artisan')
        .prefetch_related('images', 'variants'),
        slug=slug,
        status='ACTIVE'
    )

    # Related products (same category)
    related_products = list(
        Product.objects.filter(status='ACTIVE', category=product.category)
        .exclude(pk=product.pk)
        .select_related('category')
        .prefetch_related(Prefetch('images', queryset=ProductImage.objects.order_by('-is_primary', 'order')))
        .order_by('-sold_count')[:8]
    )

    # Reviews
    from apps.reviews.models import Review
    reviews = product.reviews.filter(is_approved=True).select_related('user')[:settings.REVIEWS_PER_PAGE]
    rating_breakdown = _get_rating_breakdown(product)

    # Wishlist check
    is_wishlisted = False
    if request.user.is_authenticated:
        is_wishlisted = request.user.wishlist_items.filter(product=product).exists()

    return render(request, 'pages/product_detail.html', {
        'product': product,
        'related_products': related_products,
        'reviews': reviews,
        'rating_breakdown': rating_breakdown,
        'is_wishlisted': is_wishlisted,
    })


def _get_rating_breakdown(product) -> dict:
    """Return {5: count, 4: count, ...} for rating breakdown bar chart."""
    from apps.reviews.models import Review
    from django.db.models import Count
    breakdown = {i: 0 for i in range(1, 6)}
    qs = Review.objects.filter(product=product, is_approved=True).values('rating').annotate(count=Count('id'))
    for row in qs:
        breakdown[row['rating']] = row['count']
    return breakdown


def artisan_list(request):
    """All artisans page."""
    artisans = (
        Artisan.objects.prefetch_related('products')
        .annotate(product_count=models.Count('products', filter=models.Q(products__status='ACTIVE')))
        .order_by('-is_featured', 'name')
    )
    return render(request, 'pages/artisans.html', {
        'artisans': artisans,
    })


def artisan_detail(request, slug):
    """Artisan profile page with their products."""
    artisan = get_object_or_404(Artisan, slug=slug)
    products = (
        Product.objects.filter(artisan=artisan, status='ACTIVE')
        .select_related('category')
        .prefetch_related(Prefetch('images', queryset=ProductImage.objects.order_by('-is_primary', 'order')))
        .order_by('-created_at')
    )
    paginator = Paginator(products, settings.PRODUCTS_PER_PAGE)
    products_page = paginator.page(request.GET.get('page', 1))

    return render(request, 'pages/artisan.html', {
        'artisan': artisan,
        'products': products_page,
    })


# Error handlers
def error_400(request, exception=None):
    return render(request, 'errors/400.html', status=400)


def error_403(request, exception=None):
    return render(request, 'errors/403.html', status=403)


def error_404(request, exception=None):
    return render(request, 'errors/404.html', status=404)


def error_500(request):
    return render(request, 'errors/500.html', status=500)


def health_check(request):
    """Simple health check endpoint for Docker/load balancer."""
    return JsonResponse({'status': 'ok'})
