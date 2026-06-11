"""
Cart views: cart page, add/update/remove items, coupon validation.
"""
from decimal import Decimal
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST
from django_ratelimit.decorators import ratelimit

from apps.orders.cart import (
    get_or_create_cart, add_to_cart, update_cart_item,
    remove_from_cart, validate_coupon
)


def cart_page(request):
    """Full cart page."""
    cart = get_or_create_cart(request)
    items = cart.items.select_related('product', 'variant', 'product__category').prefetch_related('product__images')
    subtotal = cart.get_subtotal()
    shipping = cart.get_shipping_charge()
    total = cart.get_total()

    from django.conf import settings
    free_shipping_remaining = max(Decimal('0'), settings.FREE_SHIPPING_THRESHOLD - subtotal)

    return render(request, 'pages/cart.html', {
        'cart': cart,
        'items': items,
        'subtotal': subtotal,
        'shipping': shipping,
        'total': total,
        'free_shipping_remaining': free_shipping_remaining,
    })


def cart_drawer(request):
    """Cart drawer partial for HTMX."""
    cart = get_or_create_cart(request)
    items = cart.items.select_related('product', 'variant').prefetch_related('product__images')
    return render(request, 'components/cart_drawer.html', {
        'cart': cart,
        'items': items,
        'subtotal': cart.get_subtotal(),
        'total': cart.get_total(),
    })


@require_POST
@ratelimit(key='ip', rate='60/m', method='POST', block=True)
def cart_add(request, product_id: int):
    """Add product to cart (HTMX)."""
    variant_id = request.POST.get('variant_id') or None
    try:
        quantity = int(request.POST.get('quantity', 1))
        quantity = max(1, min(quantity, 10))
    except (ValueError, TypeError):
        quantity = 1

    result = add_to_cart(request, product_id, variant_id, quantity)

    if request.headers.get('HX-Request'):
        return render(request, 'components/cart_count.html', {'cart_count': result.get('cart_count', 0)})

    return JsonResponse(result)


@require_POST
def cart_update(request, item_id: int):
    """Update cart item quantity (HTMX)."""
    try:
        quantity = int(request.POST.get('quantity', 1))
    except (ValueError, TypeError):
        quantity = 1

    result = update_cart_item(request, item_id, quantity)

    if request.headers.get('HX-Request'):
        cart = get_or_create_cart(request)
        items = cart.items.select_related('product', 'variant').prefetch_related('product__images')
        return render(request, 'components/cart_items.html', {
            'cart': cart,
            'items': items,
            'subtotal': cart.get_subtotal(),
            'total': cart.get_total(),
        })

    return JsonResponse(result)


@require_POST
def cart_remove(request, item_id: int):
    """Remove item from cart (HTMX)."""
    result = remove_from_cart(request, item_id)

    if request.headers.get('HX-Request'):
        cart = get_or_create_cart(request)
        items = cart.items.select_related('product', 'variant').prefetch_related('product__images')
        return render(request, 'components/cart_items.html', {
            'cart': cart,
            'items': items,
            'subtotal': cart.get_subtotal(),
            'total': cart.get_total(),
        })

    return JsonResponse(result)


@require_POST
def coupon_apply(request):
    """Validate and apply coupon code (HTMX)."""
    code = request.POST.get('coupon_code', '').strip()
    cart = get_or_create_cart(request)
    subtotal = cart.get_subtotal()

    if not request.user.is_authenticated:
        if request.headers.get('HX-Request'):
            return render(request, 'components/coupon_result.html', {
                'error': 'Please log in to apply a coupon.'
            })
        return JsonResponse({'valid': False, 'message': 'Please log in to apply a coupon.'})

    result = validate_coupon(code, request.user, subtotal)

    if request.headers.get('HX-Request'):
        return render(request, 'components/coupon_result.html', result)

    return JsonResponse({
        'valid': result['valid'],
        'message': result['message'],
        'discount': str(result['discount']),
    })
