"""
Razorpay client and helper functions.
"""
import hmac
import hashlib
import logging
from decimal import Decimal, ROUND_HALF_UP

import razorpay
from django.conf import settings

logger = logging.getLogger(__name__)

_client = None


def get_client():
    """Lazy-initialize Razorpay client."""
    global _client
    if _client is None:
        _client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
    return _client


def create_razorpay_order(order) -> dict:
    """
    Create a Razorpay order for the given Django Order.
    Returns payment data dict for the frontend Razorpay widget.
    Never pass amount as raw float — use quantized Decimal → int paise.
    """
    client = get_client()

    # Convert to paise — MUST use quantized Decimal before int()
    amount_paise = int((order.total * 100).quantize(Decimal('1'), rounding=ROUND_HALF_UP))

    rz_order = client.order.create({
        'amount': amount_paise,
        'currency': 'INR',
        'receipt': order.order_number,
        'notes': {
            'order_id': str(order.id),
            'user_id': str(order.user_id),
        }
    })

    # Create Payment record
    from apps.payments.models import Payment
    Payment.objects.create(
        order=order,
        razorpay_order_id=rz_order['id'],
        amount=order.total,
        status='CREATED',
    )

    return {
        'razorpay_order_id': rz_order['id'],
        'amount': amount_paise,
        'currency': 'INR',
        'key': settings.RAZORPAY_KEY_ID,
        'name': 'ArtisanBazaar',
        'description': f'Order {order.order_number}',
        'prefill': {
            'name': order.user.get_full_name(),
            'email': order.user.email or '',
            'contact': order.user.phone or '',
        },
        'theme': {'color': '#E8592A'},
        'order_number': order.order_number,
    }


def verify_payment_signature(razorpay_order_id: str, razorpay_payment_id: str, razorpay_signature: str) -> bool:
    """
    Verify Razorpay payment signature server-side.
    ALWAYS verify — never trust client-side callback alone.
    """
    try:
        client = get_client()
        client.utility.verify_payment_signature({
            'razorpay_order_id': razorpay_order_id,
            'razorpay_payment_id': razorpay_payment_id,
            'razorpay_signature': razorpay_signature,
        })
        return True
    except razorpay.errors.SignatureVerificationError:
        logger.warning(
            'Razorpay signature verification failed for order %s, payment %s',
            razorpay_order_id, razorpay_payment_id
        )
        return False


def verify_webhook_signature(body: bytes, signature: str) -> bool:
    """Verify Razorpay webhook payload signature."""
    expected = hmac.new(
        settings.RAZORPAY_WEBHOOK_SECRET.encode(),
        body,
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


def initiate_refund(razorpay_payment_id: str, amount_paise: int, notes: dict = None) -> dict:
    """Initiate a refund via Razorpay API."""
    client = get_client()
    payload = {'amount': amount_paise}
    if notes:
        payload['notes'] = notes
    return client.payment.refund(razorpay_payment_id, payload)
