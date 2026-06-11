"""
Context processors for orders app.
Injects cart item count into every template context.
"""
from .cart import get_or_create_cart


def cart(request):
    """Inject cart item count for header badge."""
    try:
        cart_obj = get_or_create_cart(request)
        cart_count = cart_obj.item_count
    except Exception:
        cart_count = 0
    return {'cart_count': cart_count}
