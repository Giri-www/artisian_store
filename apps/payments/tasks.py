"""
Payment-related Celery tasks: refunds.
"""
import logging
from celery import shared_task
from decimal import Decimal, ROUND_HALF_UP

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def initiate_refund(self, payment_id: int):
    """Initiate a Razorpay refund for a payment."""
    from apps.payments.models import Payment
    from apps.payments.razorpay_client import initiate_refund as rz_refund

    try:
        payment = Payment.objects.select_related('order').get(id=payment_id)
    except Payment.DoesNotExist:
        logger.error('Refund task: Payment %d not found.', payment_id)
        return

    if payment.status not in ('CAPTURED', 'AUTHORIZED'):
        logger.info('Refund task: Payment %d status is %s, skipping.', payment_id, payment.status)
        return

    if not payment.razorpay_payment_id:
        logger.error('Refund task: Payment %d has no razorpay_payment_id.', payment_id)
        return

    try:
        amount_paise = int((payment.amount * 100).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
        result = rz_refund(
            payment.razorpay_payment_id,
            amount_paise,
            notes={'order': payment.order.order_number}
        )
        payment.status = 'REFUND_INITIATED'
        payment.refund_id = result.get('id', '')
        payment.save(update_fields=['status', 'refund_id'])
        logger.info('Refund initiated for payment %d: %s', payment_id, result.get('id'))
    except Exception as exc:
        logger.exception('Refund failed for payment %d: %s', payment_id, str(exc))
        raise self.retry(exc=exc, countdown=300)
