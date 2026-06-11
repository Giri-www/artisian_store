"""Wishlist views."""
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404
from django.views.decorators.http import require_POST

from apps.products.models import Product
from .models import WishlistItem


@login_required
def wishlist_page(request):
    items = request.user.wishlist_items.select_related('product__category').prefetch_related('product__images')
    return render(request, 'accounts/wishlist.html', {'items': items})


@login_required
@require_POST
def wishlist_toggle(request, product_id):
    """Toggle product in/out of wishlist (HTMX)."""
    product = get_object_or_404(Product, id=product_id, status='ACTIVE')
    item, created = WishlistItem.objects.get_or_create(user=request.user, product=product)

    if not created:
        item.delete()
        wishlisted = False
    else:
        wishlisted = True

    wishlist_count = request.user.wishlist_items.count()

    if request.headers.get('HX-Request'):
        return render(request, 'components/wishlist_button.html', {
            'product': product,
            'wishlisted': wishlisted,
        })

    return JsonResponse({'wishlisted': wishlisted, 'wishlist_count': wishlist_count})
