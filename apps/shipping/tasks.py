"""Shipping Celery tasks."""
import logging
from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=5)
def create_shiprocket_order(self, order_id: int):
    """Create Shiprocket order after payment confirmation."""
    from apps.orders.models import Order
    from apps.shipping.shiprocket import create_order

    try:
        order = Order.objects.get(id=order_id)
        result = create_order(order)
        shiprocket_order_id = result.get('order_id', '')
        if shiprocket_order_id:
            order.shiprocket_order_id = str(shiprocket_order_id)
            order.save(update_fields=['shiprocket_order_id'])
            logger.info('Shiprocket order created: %s for %s', shiprocket_order_id, order.order_number)
    except Order.DoesNotExist:
        logger.error('create_shiprocket_order: order %d not found.', order_id)
    except Exception as exc:
        logger.exception('create_shiprocket_order failed for order %d: %s', order_id, str(exc))
        raise self.retry(exc=exc, countdown=120)
