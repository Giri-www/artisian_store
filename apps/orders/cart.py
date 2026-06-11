"""
Cart service functions: get_or_create, add, update, remove, merge.
"""
from decimal import Decimal
import logging

from django.db import transaction
from django.conf import settings

logger = logging.getLogger(__name__)


def get_or_create_cart(request):
    """
    Get or create a cart for the current request.
    Uses user FK for authenticated users, session_key for guests.
    """
    from .models import Cart

    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        return cart
    else:
        if not request.session.session_key:
            request.session.create()
        session_key = request.session.session_key
        cart, _ = Cart.objects.get_or_create(
            session_key=session_key,
            user__isnull=True,
            defaults={'session_key': session_key}
        )
        return cart


def add_to_cart(request, product_id: int, variant_id: int = None, quantity: int = 1) -> dict:
    """
    Add a product to cart. Returns {'success': bool, 'cart_count': int, 'message': str}.
    """
    from apps.products.models import Product, ProductVariant
    from .models import CartItem

    try:
        product = Product.objects.get(id=product_id, status='ACTIVE')
    except Product.DoesNotExist:
        return {'success': False, 'message': 'Product not found.'}

    variant = None
    if variant_id:
        try:
            variant = ProductVariant.objects.get(id=variant_id, product=product, is_active=True)
        except ProductVariant.DoesNotExist:
            return {'success': False, 'message': 'Variant not available.'}

    # Check stock
    available_stock = variant.stock if variant else product.stock
    if available_stock < quantity:
        return {'success': False, 'message': f'Only {available_stock} units available.'}

    with transaction.atomic():
        cart = get_or_create_cart(request)
        item, created = CartItem.objects.get_or_create(
            cart=cart,
            product=product,
            variant=variant,
            defaults={'quantity': quantity}
        )
        if not created:
            new_qty = item.quantity + quantity
            if new_qty > available_stock:
                new_qty = available_stock
            item.quantity = new_qty
            item.save(update_fields=['quantity'])

    return {
        'success': True,
        'message': f'"{product.name}" added to cart.',
        'cart_count': cart.item_count,
    }


def update_cart_item(request, item_id: int, quantity: int) -> dict:
    """Update quantity of a cart item."""
    from .models import CartItem

    cart = get_or_create_cart(request)
    try:
        item = CartItem.objects.select_related('product', 'variant').get(id=item_id, cart=cart)
    except CartItem.DoesNotExist:
        return {'success': False, 'message': 'Item not found in cart.'}

    if quantity <= 0:
        item.delete()
        return {'success': True, 'message': 'Item removed.', 'cart_count': cart.item_count}

    available_stock = item.variant.stock if item.variant else item.product.stock
    if quantity > available_stock:
        quantity = available_stock

    item.quantity = quantity
    item.save(update_fields=['quantity'])
    return {'success': True, 'message': 'Cart updated.', 'cart_count': cart.item_count}


def remove_from_cart(request, item_id: int) -> dict:
    """Remove an item from the cart."""
    from .models import CartItem

    cart = get_or_create_cart(request)
    deleted, _ = CartItem.objects.filter(id=item_id, cart=cart).delete()
    if deleted:
        return {'success': True, 'message': 'Item removed.', 'cart_count': cart.item_count}
    return {'success': False, 'message': 'Item not found.'}


def merge_guest_cart(session_key: str, user) -> None:
    """
    Merge a guest cart (by session_key) into the user's cart after login.
    Sums quantities on duplicate products; respects stock limits.
    """
    from .models import Cart, CartItem

    if not session_key:
        return

    try:
        guest_cart = Cart.objects.prefetch_related('items__product', 'items__variant').get(
            session_key=session_key, user__isnull=True
        )
    except Cart.DoesNotExist:
        return

    if not guest_cart.items.exists():
        guest_cart.delete()
        return

    user_cart, _ = Cart.objects.get_or_create(user=user)

    with transaction.atomic():
        for guest_item in guest_cart.items.all():
            product = guest_item.product
            variant = guest_item.variant
            available_stock = variant.stock if variant else product.stock

            user_item, created = CartItem.objects.get_or_create(
                cart=user_cart,
                product=product,
                variant=variant,
                defaults={'quantity': min(guest_item.quantity, available_stock)}
            )
            if not created:
                new_qty = min(user_item.quantity + guest_item.quantity, available_stock)
                user_item.quantity = new_qty
                user_item.save(update_fields=['quantity'])

        guest_cart.delete()
    logger.info('Merged guest cart (session %s) into user %s cart.', session_key[:8], user.pk)


def validate_coupon(code: str, user, subtotal: Decimal) -> dict:
    """
    Validate a coupon code.
    Returns {'valid': bool, 'discount': Decimal, 'message': str, 'coupon': Coupon|None}
    """
    from .models import Coupon
    from django.utils import timezone

    try:
        coupon = Coupon.objects.get(code=code.upper().strip())
    except Coupon.DoesNotExist:
        return {'valid': False, 'discount': Decimal('0'), 'message': 'Coupon not found.', 'coupon': None}

    is_valid, msg = coupon.is_valid()
    if not is_valid:
        return {'valid': False, 'discount': Decimal('0'), 'message': str(msg), 'coupon': None}

    if subtotal < coupon.min_order_value:
        return {
            'valid': False,
            'discount': Decimal('0'),
            'message': f'Minimum order value ₹{coupon.min_order_value} required.',
            'coupon': None
        }

    # Per-user limit check
    from apps.orders.models import Order
    user_usage = Order.objects.filter(user=user, coupon_code=code.upper()).count()
    if user_usage >= coupon.per_user_limit:
        return {
            'valid': False,
            'discount': Decimal('0'),
            'message': 'You have already used this coupon.',
            'coupon': None
        }

    discount = coupon.calculate_discount(subtotal)
    return {
        'valid': True,
        'discount': discount,
        'message': f'Coupon applied! You save ₹{discount}.',
        'coupon': coupon
    }
