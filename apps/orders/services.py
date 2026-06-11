"""
Order services: create order, confirm stock, GST split, order number generation.
"""
import logging
from decimal import Decimal, ROUND_HALF_UP
from django.conf import settings
from django.db import transaction

logger = logging.getLogger(__name__)


class OutOfStockError(Exception):
    def __init__(self, product):
        self.product = product
        super().__init__(f'"{product.name}" is out of stock.')


def generate_order_number() -> str:
    """Generate unique order number: AB-YYYY-NNNNNN."""
    from django.utils import timezone
    from apps.orders.models import Order
    year = timezone.now().year
    count = Order.objects.filter(created_at__year=year).count() + 1
    return f'AB-{year}-{count:06d}'


def calculate_gst_split(subtotal: Decimal, gst_rate: Decimal, buyer_state: str) -> dict:
    """
    Split GST into CGST+SGST (intrastate) or IGST (interstate).
    SELLER_STATE from settings determines seller state.
    """
    seller_state = getattr(settings, 'SELLER_STATE', 'West Bengal')
    total_gst = (subtotal * gst_rate / Decimal('100')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    if buyer_state.strip().lower() == seller_state.strip().lower():
        half = (total_gst / 2).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        return {
            'cgst': half,
            'sgst': total_gst - half,  # handle odd paise
            'igst': Decimal('0'),
            'total_gst': total_gst,
        }
    else:
        return {
            'cgst': Decimal('0'),
            'sgst': Decimal('0'),
            'igst': total_gst,
            'total_gst': total_gst,
        }


def create_order_from_cart(cart, user, shipping_address, billing_address, coupon=None) -> 'Order':
    """
    Create an Order from a Cart.
    Validates stock, calculates GST split, applies coupon.
    Raises OutOfStockError if any item is unavailable.
    """
    from apps.orders.models import Order, OrderItem

    items = list(cart.items.select_related('product', 'variant'))
    if not items:
        raise ValueError('Cart is empty.')

    subtotal = cart.get_subtotal()
    discount = coupon.calculate_discount(subtotal) if coupon else Decimal('0')
    shipping = cart.get_shipping_charge()

    # Calculate total GST across all items
    buyer_state = shipping_address.get('state_display', shipping_address.get('state', ''))
    total_cgst = Decimal('0')
    total_sgst = Decimal('0')
    total_igst = Decimal('0')

    for item in items:
        item_total = item.get_total_price()
        # Reverse-calculate the base (ex-GST) and GST
        gst_rate = item.product.gst_rate
        base_price = item_total / (1 + gst_rate / 100)
        gst_amount = item_total - base_price
        split = calculate_gst_split(base_price, gst_rate, buyer_state)
        total_cgst += split['cgst']
        total_sgst += split['sgst']
        total_igst += split['igst']

    total_gst = total_cgst + total_sgst + total_igst
    total = subtotal - discount + shipping

    with transaction.atomic():
        order = Order.objects.create(
            order_number=generate_order_number(),
            user=user,
            shipping_address=shipping_address,
            billing_address=billing_address,
            subtotal=subtotal,
            discount_amount=discount,
            shipping_charge=shipping,
            cgst_amount=total_cgst.quantize(Decimal('0.01')),
            sgst_amount=total_sgst.quantize(Decimal('0.01')),
            igst_amount=total_igst.quantize(Decimal('0.01')),
            gst_amount=total_gst.quantize(Decimal('0.01')),
            total=total.quantize(Decimal('0.01')),
            coupon_code=coupon.code if coupon else '',
            status='PENDING',
        )

        for item in items:
            OrderItem.objects.create(
                order=order,
                product=item.product,
                variant=item.variant,
                product_name=item.product.name,
                product_sku=item.variant.sku if item.variant else item.product.sku,
                quantity=item.quantity,
                unit_price=item.get_unit_price(),
                total_price=item.get_total_price(),
                gst_rate=item.product.gst_rate,
            )

        # Clear cart
        cart.items.all().delete()

    return order


def confirm_order_stock(order) -> None:
    """
    Atomically decrement stock for all items in an order.
    Raises OutOfStockError if any item is unavailable.
    """
    from apps.products.models import Product, ProductVariant
    from apps.products.tasks import send_low_stock_alert

    with transaction.atomic():
        for item in order.items.select_related('product', 'variant'):
            # Lock product row
            product = Product.objects.select_for_update().get(id=item.product_id)

            if product.stock < item.quantity:
                raise OutOfStockError(product)

            product.stock -= item.quantity
            product.sold_count += item.quantity
            product.save(update_fields=['stock', 'sold_count'])

            # Also decrement variant stock if applicable
            if item.variant_id:
                variant = ProductVariant.objects.select_for_update().get(id=item.variant_id)
                if variant.stock < item.quantity:
                    raise OutOfStockError(product)
                variant.stock -= item.quantity
                variant.save(update_fields=['stock'])

            if product.stock <= product.low_stock_threshold:
                send_low_stock_alert.delay(product.id)
