"""
URL configuration for ArtisanBazaar.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.sitemaps.views import sitemap

from apps.products.sitemaps import ProductSitemap, CategorySitemap
from apps.accounts.sitemaps import StaticViewSitemap

sitemaps = {
    'products': ProductSitemap,
    'categories': CategorySitemap,
    'static': StaticViewSitemap,
}

urlpatterns = [
    # Admin
    path(getattr(settings, 'ADMIN_URL', 'admin/'), admin.site.urls),

    # Core pages
    path('', include('apps.products.urls.storefront')),

    # Accounts
    path('accounts/', include('apps.accounts.urls')),

    # Products
    path('products/', include('apps.products.urls.products')),

    # Search
    path('search/', include('apps.search.urls')),

    # Cart & Orders
    path('cart/', include('apps.orders.urls.cart')),
    path('checkout/', include('apps.orders.urls.checkout')),
    path('orders/', include('apps.orders.urls.orders')),

    # Payments
    path('payments/', include('apps.payments.urls')),

    # Shipping
    path('shipping/', include('apps.shipping.urls')),

    # Reviews
    path('reviews/', include('apps.reviews.urls')),

    # Wishlist
    path('wishlist/', include('apps.wishlist.urls')),

    # Notifications
    path('notifications/', include('apps.notifications.urls')),

    # Analytics (admin only)
    path('analytics/', include('apps.analytics.urls')),

    # SEO
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps}, name='django.contrib.sitemaps.views.sitemap'),
    path('robots.txt', include('apps.products.urls.seo')),
]

# Debug toolbar
if settings.DEBUG:
    import debug_toolbar
    urlpatterns = [
        path('__debug__/', include(debug_toolbar.urls)),
    ] + urlpatterns
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Custom error handlers
handler400 = 'apps.products.views.error_400'
handler403 = 'apps.products.views.error_403'
handler404 = 'apps.products.views.error_404'
handler500 = 'apps.products.views.error_500'
