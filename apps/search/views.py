"""Search views: live suggestions + full results."""
from django.conf import settings
from django.core.paginator import Paginator
from django.db import connection
from django.db.models import Prefetch, Q
from django.shortcuts import render

from apps.products.models import Product, ProductImage, Category


def _is_postgres():
    return 'postgresql' in connection.settings_dict.get('ENGINE', '')


def search_view(request):
    """Full search results page."""
    q = request.GET.get('q', '').strip()
    products_page = None
    total_count = 0

    if q:
        if _is_postgres():
            from django.contrib.postgres.search import SearchQuery, SearchRank
            query = SearchQuery(q, config='english')
            products = (
                Product.objects.filter(status='ACTIVE', search_vector=query)
                .annotate(rank=SearchRank('search_vector', query))
                .order_by('-rank')
                .select_related('category')
                .prefetch_related(Prefetch('images', queryset=ProductImage.objects.order_by('-is_primary', 'order')))
            )
            if not products.exists():
                from django.contrib.postgres.search import TrigramSimilarity
                products = (
                    Product.objects.filter(status='ACTIVE')
                    .annotate(similarity=TrigramSimilarity('name', q))
                    .filter(similarity__gt=0.2)
                    .order_by('-similarity')
                    .select_related('category')
                    .prefetch_related(Prefetch('images', queryset=ProductImage.objects.order_by('-is_primary', 'order')))
                )
        else:
            products = (
                Product.objects.filter(
                    Q(status='ACTIVE') & (
                        Q(name__icontains=q) |
                        Q(short_description__icontains=q) |
                        Q(description__icontains=q) |
                        Q(material__icontains=q) |
                        Q(origin_state__icontains=q)
                    )
                )
                .select_related('category')
                .prefetch_related(Prefetch('images', queryset=ProductImage.objects.order_by('-is_primary', 'order')))
                .order_by('-is_featured', '-created_at')
            )

        total_count = products.count()
        paginator = Paginator(products, settings.PRODUCTS_PER_PAGE)
        products_page = paginator.get_page(request.GET.get('page', 1))

    # Popular searches: top category names + featured product names, deduplicated
    popular_searches = list(
        Category.objects.filter(is_active=True)
        .order_by('order', 'name')
        .values_list('name', flat=True)[:5]
    )
    featured_terms = list(
        Product.objects.filter(status='ACTIVE', is_featured=True)
        .order_by('-created_at')
        .values_list('name', flat=True)[:8]
    )
    seen = set(popular_searches)
    for t in featured_terms:
        if t not in seen and len(popular_searches) < 10:
            popular_searches.append(t)
            seen.add(t)

    return render(request, 'pages/search.html', {
        'query': q,
        'products': products_page,
        'total_count': total_count,
        'popular_searches': popular_searches,
    })


def search_suggestions(request):
    """Live search suggestions for the header search bar (HTMX)."""
    q = request.GET.get('q', '').strip()
    suggestions = []

    if len(q) >= 2:
        if _is_postgres():
            from django.contrib.postgres.search import SearchQuery, SearchRank, TrigramSimilarity
            query = SearchQuery(q, config='english')
            suggestions = list(
                Product.objects.filter(status='ACTIVE', search_vector=query)
                .annotate(rank=SearchRank('search_vector', query))
                .order_by('-rank')
                .only('name', 'slug', 'sale_price')
                .prefetch_related(Prefetch('images', queryset=ProductImage.objects.order_by('-is_primary', 'order')))
                [:8]
            )
            if len(suggestions) < 5:
                extra = list(
                    Product.objects.filter(status='ACTIVE')
                    .annotate(similarity=TrigramSimilarity('name', q))
                    .filter(similarity__gt=0.2)
                    .exclude(pk__in=[p.pk for p in suggestions])
                    .order_by('-similarity')
                    .only('name', 'slug', 'sale_price')
                    [:5 - len(suggestions)]
                )
                suggestions.extend(extra)
        else:
            suggestions = list(
                Product.objects.filter(
                    status='ACTIVE',
                    name__icontains=q
                )
                .only('name', 'slug', 'sale_price')
                .prefetch_related(Prefetch('images', queryset=ProductImage.objects.order_by('-is_primary', 'order')))
                .order_by('-is_featured')
                [:8]
            )

    return render(request, 'components/search_suggestions.html', {
        'suggestions': suggestions,
        'query': q,
    })
