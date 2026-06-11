"""
Order-related Celery tasks: emails, notifications.
"""
import logging
from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def send_order_confirmation_email(self, order_id: int):
    """Send order confirmation email to customer."""
    from django.core.mail import EmailMultiAlternatives
    from django.template.loader import render_to_string
    from django.conf import settings
    from apps.orders.models import Order

    try:
        order = Order.objects.select_related('user').prefetch_related(
            'items__product', 'items__variant'
        ).get(id=order_id)

        context = {'order': order, 'site_name': 'ArtisanBazaar'}
        html_body = render_to_string('emails/order_confirmation.html', context)
        text_body = render_to_string('emails/order_confirmation.txt', context)

        msg = EmailMultiAlternatives(
            subject=f'Order Confirmed – {order.order_number} | ArtisanBazaar',
            body=text_body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[order.user.email] if order.user.email else [],
        )
        msg.attach_alternative(html_body, 'text/html')

        if order.user.email:
            msg.send()
            logger.info('Confirmation email sent for order %s', order.order_number)

    except Order.DoesNotExist:
        logger.error('Order confirmation email: order %d not found.', order_id)
    except Exception as exc:
        logger.exception('Order confirmation email failed for order %d: %s', order_id, str(exc))
        raise self.retry(exc=exc, countdown=60)


@shared_task(bind=True, max_retries=3)
def send_order_shipped_email(self, order_id: int):
    """Send shipment notification email."""
    from django.core.mail import EmailMultiAlternatives
    from django.template.loader import render_to_string
    from django.conf import settings
    from apps.orders.models import Order

    try:
        order = Order.objects.select_related('user').get(id=order_id)
        context = {'order': order, 'site_name': 'ArtisanBazaar'}
        html_body = render_to_string('emails/order_shipped.html', context)
        text_body = render_to_string('emails/order_shipped.txt', context)

        msg = EmailMultiAlternatives(
            subject=f'Your Order {order.order_number} Has Been Shipped!',
            body=text_body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[order.user.email] if order.user.email else [],
        )
        msg.attach_alternative(html_body, 'text/html')

        if order.user.email:
            msg.send()

    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)
