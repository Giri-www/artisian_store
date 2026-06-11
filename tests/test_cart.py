"""
Tests for cart math, coupon validation, and stock checking.
Coverage target: ≥80% for orders/cart.py and coupon logic.
"""
import pytest
from decimal import Decimal
from django.utils import timezone
from datetime import timedelta


@pytest.mark.django_db
class TestCartMath:
    def test_cart_subtotal(self, product, client_with_user):
        """Cart subtotal is sum of (price × qty) for all items."""
        from apps.orders.cart import get_or_create_cart, add_to_cart

        # Add items via view
        response = client_with_user.post(f'/cart/add/{product.id}/', {'quantity': 2})
        cart = get_or_create_cart(client_with_user)
        subtotal = cart.get_subtotal()
        assert subtotal == product.sale_price * 2

    def test_cart_free_shipping_threshold(self, product, client_with_user):
        """No shipping charge when subtotal ≥ ₹499."""
        from apps.orders.cart import get_or_create_cart
        from django.conf import settings

        client_with_user.post(f'/cart/add/{product.id}/', {'quantity': 1})
        cart = get_or_create_cart(client_with_user)

        if cart.get_subtotal() >= settings.FREE_SHIPPING_THRESHOLD:
            assert cart.get_shipping_charge() == Decimal('0')
        else:
            assert cart.get_shipping_charge() == settings.DEFAULT_SHIPPING_CHARGE

    def test_cart_total_equals_subtotal_plus_shipping(self, product, client_with_user):
        """Total = subtotal + shipping - 0 discount."""
        from apps.orders.cart import get_or_create_cart

        client_with_user.post(f'/cart/add/{product.id}/', {'quantity': 1})
        cart = get_or_create_cart(client_with_user)
        expected = cart.get_subtotal() + cart.get_shipping_charge()
        assert cart.get_total() == expected


@pytest.mark.django_db
class TestCouponValidation:
    def test_valid_coupon_applies_discount(self, coupon, user):
        """Valid coupon returns discount."""
        from apps.orders.cart import validate_coupon
        result = validate_coupon('SAVE10', user, Decimal('1000.00'))
        assert result['valid'] is True
        assert result['discount'] > Decimal('0')

    def test_coupon_expired(self, user):
        """Expired coupon is rejected."""
        from apps.orders.cart import validate_coupon
        from apps.orders.models import Coupon
        expired_coupon = Coupon.objects.create(
            code='EXPIRED',
            discount_type='FLAT',
            value=Decimal('50.00'),
            valid_from=timezone.now() - timedelta(days=10),
            valid_until=timezone.now() - timedelta(days=1),
            is_active=True,
        )
        result = validate_coupon('EXPIRED', user, Decimal('500.00'))
        assert result['valid'] is False
        assert 'expired' in result['message'].lower()

    def test_coupon_min_order_not_met(self, coupon, user):
        """Coupon rejected when order is below minimum value."""
        from apps.orders.cart import validate_coupon
        result = validate_coupon('SAVE10', user, Decimal('100.00'))
        assert result['valid'] is False
        assert 'minimum' in result['message'].lower()

    def test_coupon_max_discount_cap(self, user):
        """Percentage coupon never exceeds max_discount cap."""
        from apps.orders.cart import validate_coupon
        from apps.orders.models import Coupon
        big_coupon = Coupon.objects.create(
            code='BIG50',
            discount_type='PERCENT',
            value=Decimal('50.00'),
            min_order_value=Decimal('0'),
            max_discount=Decimal('200.00'),
            valid_from=timezone.now() - timedelta(days=1),
            valid_until=timezone.now() + timedelta(days=30),
            is_active=True,
        )
        result = validate_coupon('BIG50', user, Decimal('2000.00'))
        # 50% of 2000 = 1000, capped at 200
        assert result['discount'] == Decimal('200.00')

    def test_inactive_coupon_rejected(self, user):
        """Inactive coupon is rejected."""
        from apps.orders.cart import validate_coupon
        from apps.orders.models import Coupon
        Coupon.objects.create(
            code='INACTIVE',
            discount_type='FLAT',
            value=Decimal('50.00'),
            valid_from=timezone.now() - timedelta(days=1),
            valid_until=timezone.now() + timedelta(days=30),
            is_active=False,
        )
        result = validate_coupon('INACTIVE', user, Decimal('500.00'))
        assert result['valid'] is False

    def test_nonexistent_coupon(self, user):
        """Non-existent coupon code returns error."""
        from apps.orders.cart import validate_coupon
        result = validate_coupon('DOESNOTEXIST', user, Decimal('500.00'))
        assert result['valid'] is False


@pytest.mark.django_db
class TestGSTSplit:
    def test_intrastate_split(self):
        """Intrastate: GST = CGST + SGST, IGST = 0."""
        from apps.orders.services import calculate_gst_split
        result = calculate_gst_split(Decimal('1000.00'), Decimal('18.00'), 'West Bengal')
        assert result['igst'] == Decimal('0')
        assert result['cgst'] + result['sgst'] == result['total_gst']
        assert result['total_gst'] == Decimal('180.00')

    def test_interstate_igst(self):
        """Interstate: GST = IGST, CGST = SGST = 0."""
        from apps.orders.services import calculate_gst_split
        result = calculate_gst_split(Decimal('1000.00'), Decimal('18.00'), 'Maharashtra')
        assert result['cgst'] == Decimal('0')
        assert result['sgst'] == Decimal('0')
        assert result['igst'] == Decimal('180.00')

    def test_gst_split_equal_halves(self):
        """CGST and SGST should be equal halves for intrastate."""
        from apps.orders.services import calculate_gst_split
        result = calculate_gst_split(Decimal('1000.00'), Decimal('12.00'), 'West Bengal')
        assert result['cgst'] == result['sgst']


@pytest.mark.django_db
class TestStockDecrement:
    def test_stock_decremented_on_confirm(self, product, user):
        """Stock is decremented when order is confirmed."""
        from apps.orders.models import Order, OrderItem
        from apps.orders.services import confirm_order_stock
        initial_stock = product.stock

        order = Order.objects.create(
            order_number='AB-TEST-001',
            user=user,
            shipping_address={'full_name': 'Test', 'phone': '9999999999', 'line1': '1 St', 'city': 'Delhi', 'state': 'DL', 'state_display': 'Delhi', 'pincode': '110001'},
            billing_address={'full_name': 'Test', 'phone': '9999999999', 'line1': '1 St', 'city': 'Delhi', 'state': 'DL', 'state_display': 'Delhi', 'pincode': '110001'},
            subtotal=product.sale_price,
            total=product.sale_price,
        )
        OrderItem.objects.create(
            order=order, product=product,
            product_name=product.name, product_sku=product.sku,
            quantity=2, unit_price=product.sale_price,
            total_price=product.sale_price * 2, gst_rate=product.gst_rate
        )

        confirm_order_stock(order)
        product.refresh_from_db()
        assert product.stock == initial_stock - 2

    def test_out_of_stock_raises_error(self, product, user):
        """OutOfStockError raised when stock insufficient."""
        from apps.orders.models import Order, OrderItem
        from apps.orders.services import confirm_order_stock, OutOfStockError

        order = Order.objects.create(
            order_number='AB-TEST-002',
            user=user,
            shipping_address={'full_name': 'Test', 'phone': '9999999999', 'line1': '1 St', 'city': 'Delhi', 'state': 'DL', 'state_display': 'Delhi', 'pincode': '110001'},
            billing_address={'full_name': 'Test', 'phone': '9999999999', 'line1': '1 St', 'city': 'Delhi', 'state': 'DL', 'state_display': 'Delhi', 'pincode': '110001'},
            subtotal=product.sale_price,
            total=product.sale_price,
        )
        OrderItem.objects.create(
            order=order, product=product,
            product_name=product.name, product_sku=product.sku,
            quantity=999,  # Way more than stock
            unit_price=product.sale_price,
            total_price=product.sale_price * 999, gst_rate=product.gst_rate
        )

        with pytest.raises(OutOfStockError):
            confirm_order_stock(order)
