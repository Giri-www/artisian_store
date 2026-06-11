"""
Tests for Razorpay signature verification and webhook idempotency.
"""
import hashlib
import hmac
import json
import pytest
from decimal import Decimal
from unittest.mock import patch, MagicMock


@pytest.mark.django_db
class TestRazorpaySignatureVerification:
    def _make_signature(self, order_id, payment_id, secret='test-secret'):
        message = f'{order_id}|{payment_id}'
        return hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()

    def test_valid_signature_returns_true(self):
        """Valid HMAC signature passes verification."""
        from apps.payments.razorpay_client import verify_payment_signature

        order_id = 'order_test123'
        payment_id = 'pay_test456'
        signature = self._make_signature(order_id, payment_id, 'test_key_secret')

        with patch('apps.payments.razorpay_client.get_client') as mock_client:
            mock_client().utility.verify_payment_signature.return_value = True
            result = verify_payment_signature(order_id, payment_id, signature)
        assert result is True

    def test_tampered_signature_returns_false(self):
        """Tampered signature fails verification."""
        from apps.payments.razorpay_client import verify_payment_signature
        import razorpay

        with patch('apps.payments.razorpay_client.get_client') as mock_client:
            mock_client().utility.verify_payment_signature.side_effect = (
                razorpay.errors.SignatureVerificationError('Signature mismatch')
            )
            result = verify_payment_signature('order_x', 'pay_y', 'bad_signature')
        assert result is False


@pytest.mark.django_db
class TestWebhookIdempotency:
    def _make_webhook_signature(self, body: bytes, secret: str) -> str:
        return hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()

    def _build_payment_captured_event(self, razorpay_order_id, payment_id):
        return {
            'event': 'payment.captured',
            'payload': {
                'payment': {
                    'entity': {
                        'order_id': razorpay_order_id,
                        'id': payment_id,
                        'method': 'upi',
                    }
                }
            }
        }

    def test_duplicate_webhook_not_processed_twice(self, user, product):
        """Same payment.captured webhook delivered twice: order status changes only once."""
        from apps.orders.models import Order, OrderItem
        from apps.payments.models import Payment

        order = Order.objects.create(
            order_number='AB-WH-001',
            user=user,
            shipping_address={'full_name': 'Test', 'phone': '9999999999', 'line1': '1 St', 'city': 'Delhi', 'state': 'DL', 'state_display': 'Delhi', 'pincode': '110001'},
            billing_address={'full_name': 'Test', 'phone': '9999999999', 'line1': '1 St', 'city': 'Delhi', 'state': 'DL', 'state_display': 'Delhi', 'pincode': '110001'},
            subtotal=product.sale_price,
            total=product.sale_price,
            status='PENDING',
        )
        OrderItem.objects.create(
            order=order, product=product,
            product_name=product.name, product_sku=product.sku,
            quantity=1, unit_price=product.sale_price,
            total_price=product.sale_price, gst_rate=product.gst_rate
        )
        payment = Payment.objects.create(
            order=order,
            razorpay_order_id='order_test_idem',
            amount=product.sale_price,
            status='CREATED',
        )

        from apps.payments.views import _handle_payment_captured

        event = self._build_payment_captured_event('order_test_idem', 'pay_test_789')

        with patch('apps.orders.tasks.send_order_confirmation_email.delay'), \
             patch('apps.shipping.tasks.create_shiprocket_order.delay'):
            _handle_payment_captured(event)

        order.refresh_from_db()
        payment.refresh_from_db()
        assert order.status == 'CONFIRMED'
        assert payment.status == 'CAPTURED'

        # Fire again — should not change status or raise errors
        with patch('apps.orders.tasks.send_order_confirmation_email.delay'), \
             patch('apps.shipping.tasks.create_shiprocket_order.delay'):
            _handle_payment_captured(event)

        order.refresh_from_db()
        assert order.status == 'CONFIRMED'  # Unchanged


@pytest.mark.django_db
class TestOTPService:
    def test_otp_generated_and_verified(self):
        """OTP can be generated and successfully verified."""
        from apps.accounts.otp import generate_otp, verify_otp

        phone = '9876543210'
        otp, created = generate_otp(phone)
        assert created is True
        assert len(otp) == 6
        assert otp.isdigit()

        success, msg = verify_otp(phone, otp)
        assert success is True

    def test_wrong_otp_fails(self):
        """Wrong OTP returns failure."""
        from apps.accounts.otp import generate_otp, verify_otp

        phone = '9123456789'
        otp, _ = generate_otp(phone)
        success, msg = verify_otp(phone, '000000')
        assert success is False

    def test_otp_consumed_after_success(self):
        """OTP can only be used once."""
        from apps.accounts.otp import generate_otp, verify_otp

        phone = '9000000001'
        otp, _ = generate_otp(phone)
        verify_otp(phone, otp)  # First use — succeeds
        success, msg = verify_otp(phone, otp)  # Second use — should fail
        assert success is False  # OTP deleted after first success
