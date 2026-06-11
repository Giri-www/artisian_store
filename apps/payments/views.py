"""
Payment views: callback (frontend), webhook (server-to-server).
"""
import json
import logging

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from apps.orders.models import Order
from apps.payments.models import Payment
from apps.payments.razorpay_client import verify_payment_signature, verify_webhook_signature

logger = logging.getLogger(__name__)


@login_required
@require_POST
def payment_callback(request):
    """
    Frontend callback after Razorpay payment.
    Verifies signature; webhook is the authoritative source for status.
    """
    razorpay_order_id = request.POST.get('razorpay_order_id', '')
    razorpay_payment_id = request.POST.get('razorpay_payment_id', '')
    razorpay_signature = request.POST.get('razorpay_signature', '')

    if not all([razorpay_order_id, razorpay_payment_id, razorpay_signature]):
        logger.warning('Incomplete payment callback: missing fields.')
        return JsonResponse({'success': False, 'error': 'Incomplete payment data.'}, status=400)

    try:
        payment = Payment.objects.select_related('order').get(razorpay_order_id=razorpay_order_id)
    except Payment.DoesNotExist:
        logger.error('Payment not found for Razorpay order %s', razorpay_order_id)
        return JsonResponse({'success': False, 'error': 'Payment record not found.'}, status=404)

    if not verify_payment_signature(razorpay_order_id, razorpay_payment_id, razorpay_signature):
        logger.error('Invalid signature for Razorpay order %s', razorpay_order_id)
        payment.status = 'FAILED'
        payment.save(update_fields=['status'])
        return JsonResponse({'success': False, 'error': 'Payment verification failed.'}, status=400)

    # Signature valid — update payment (webhook will do the full confirmation)
    if payment.status == 'CREATED':
        payment.razorpay_payment_id = razorpay_payment_id
        payment.razorpay_signature = razorpay_signature
        payment.status = 'AUTHORIZED'
        payment.save(update_fields=['razorpay_payment_id', 'razorpay_signature', 'status'])

    order = payment.order
    return JsonResponse({
        'success': True,
        'redirect_url': f'/checkout/confirmation/{order.order_number}/',
    })


@csrf_exempt
def razorpay_webhook(request):
    """
    Razorpay webhook endpoint.
    Handles: payment.captured, payment.failed, refund.processed.
    Configure webhook secret in Razorpay dashboard.
    IDEMPOTENT: may be called multiple times for the same event.
    """
    if request.method != 'POST':
        return HttpResponse(status=405)

    signature = request.headers.get('X-Razorpay-Signature', '')
    if not signature:
        return HttpResponse(status=400)

    if not verify_webhook_signature(request.body, signature):
        logger.warning('Webhook signature mismatch.')
        return HttpResponse(status=400)

    try:
        event = json.loads(request.body)
    except json.JSONDecodeError:
        return HttpResponse(status=400)

    event_type = event.get('event', '')
    logger.info('Razorpay webhook received: %s', event_type)

    try:
        if event_type == 'payment.captured':
            _handle_payment_captured(event)
        elif event_type == 'payment.failed':
            _handle_payment_failed(event)
        elif event_type == 'refund.processed':
            _handle_refund_processed(event)
    except Exception:
        logger.exception('Error processing webhook event %s', event_type)
        # Return 200 to prevent Razorpay from retrying transient errors
        # (log and alert via Sentry instead)

    return HttpResponse(status=200)


def _handle_payment_captured(event: dict):
    """payment.captured → confirm order, decrement stock, send email."""
    from django.db import transaction
    from apps.orders.services import confirm_order_stock, OutOfStockError
    from apps.orders.tasks import send_order_confirmation_email
    from apps.shipping.tasks import create_shiprocket_order

    payload = event['payload']['payment']['entity']
    razorpay_order_id = payload['order_id']
    razorpay_payment_id = payload['id']
    method = payload.get('method', '')

    try:
        payment = Payment.objects.select_related('order').get(razorpay_order_id=razorpay_order_id)
    except Payment.DoesNotExist:
        logger.error('Webhook: Payment not found for order %s', razorpay_order_id)
        return

    # Idempotency: skip if already captured
    if payment.status == 'CAPTURED':
        logger.info('Webhook: payment %s already captured. Skipping.', razorpay_payment_id)
        return

    with transaction.atomic():
        payment.razorpay_payment_id = razorpay_payment_id
        payment.status = 'CAPTURED'
        payment.method = method
        payment.raw_webhook_payload = event
        payment.save(update_fields=['razorpay_payment_id', 'status', 'method', 'raw_webhook_payload'])

        order = payment.order
        if order.status == 'PENDING':
            try:
                confirm_order_stock(order)
            except OutOfStockError as e:
                logger.error('Stock error during webhook: %s', str(e))
                # TODO: trigger refund + notify customer
                return

            order.status = 'CONFIRMED'
            order.save(update_fields=['status'])

    # Async tasks
    send_order_confirmation_email.delay(order.id)
    create_shiprocket_order.delay(order.id)


def _handle_payment_failed(event: dict):
    """payment.failed → mark payment as failed."""
    payload = event['payload']['payment']['entity']
    razorpay_order_id = payload['order_id']

    Payment.objects.filter(
        razorpay_order_id=razorpay_order_id,
        status='CREATED'
    ).update(status='FAILED', raw_webhook_payload=event)

    logger.info('Payment failed for Razorpay order %s', razorpay_order_id)


def _handle_refund_processed(event: dict):
    """refund.processed → mark payment as refunded."""
    payload = event['payload']['refund']['entity']
    payment_id = payload.get('payment_id', '')
    refund_id = payload.get('id', '')

    updated = Payment.objects.filter(
        razorpay_payment_id=payment_id,
        status='REFUND_INITIATED'
    ).update(status='REFUNDED', refund_id=refund_id, raw_webhook_payload=event)

    if updated:
        # Update order status
        payment = Payment.objects.filter(razorpay_payment_id=payment_id).first()
        if payment:
            payment.order.status = 'REFUNDED'
            payment.order.save(update_fields=['status'])

    logger.info('Refund processed for payment %s, refund %s', payment_id, refund_id)
