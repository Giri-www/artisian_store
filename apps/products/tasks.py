"""
Celery tasks for the products app.
"""
from celery import shared_task
import logging

logger = logging.getLogger(__name__)


def _is_postgres():
    from django.db import connection
    return 'postgresql' in connection.settings_dict.get('ENGINE', '')


@shared_task(bind=True, max_retries=3)
def update_product_search_index(self, product_id: int):
    """Re-index a product in PostgreSQL FTS after update. No-op on SQLite."""
    if not _is_postgres():
        return
    try:
        from django.contrib.postgres.search import SearchVector
        from apps.products.models import Product
        Product.objects.filter(id=product_id).update(
            search_vector=(
                SearchVector('name', weight='A') +
                SearchVector('short_description', weight='B') +
                SearchVector('description', weight='B') +
                SearchVector('material', weight='C') +
                SearchVector('origin_state', weight='C')
            )
        )
    except Exception as exc:
        logger.exception('FTS index update failed for product %d', product_id)
        raise self.retry(exc=exc, countdown=60)


@shared_task
def rebuild_all_search_indexes():
    """Rebuild FTS indexes for all active products. No-op on SQLite."""
    if not _is_postgres():
        return
    from django.contrib.postgres.search import SearchVector
    from apps.products.models import Product
    Product.objects.filter(status='ACTIVE').update(
        search_vector=(
            SearchVector('name', weight='A') +
            SearchVector('short_description', weight='B') +
            SearchVector('description', weight='B') +
            SearchVector('material', weight='C') +
            SearchVector('origin_state', weight='C')
        )
    )
    logger.info('Rebuilt FTS indexes for all active products.')


@shared_task
def send_low_stock_alert(product_id: int):
    """Send low-stock email alert to admins."""
    from django.conf import settings
    from django.core.mail import send_mail
    from apps.products.models import Product
    try:
        product = Product.objects.get(id=product_id)
        send_mail(
            subject=f'Low Stock Alert: {product.name}',
            message=(
                f'Product "{product.name}" (SKU: {product.sku}) has only '
                f'{product.stock} units left.\n\nManage inventory: '
                f'https://yourdomain.com/admin/products/product/{product.id}/change/'
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[settings.SERVER_EMAIL],
            fail_silently=True,
        )
    except Product.DoesNotExist:
        logger.warning('Low stock alert: product %d not found.', product_id)
