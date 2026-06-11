"""
Order views: order list, detail, cancel, return request.
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_POST

from apps.orders.models import Order


@login_required
def order_list(request):
    """User's order list with pagination."""
    orders = request.user.orders.prefetch_related('items__product').order_by('-created_at')
    paginator = Paginator(orders, 20)
    page = paginator.get_page(request.GET.get('page', 1))
    return render(request, 'accounts/orders.html', {'orders': page})


@login_required
def order_detail(request, order_number):
    """Order detail with tracking timeline."""
    order = get_object_or_404(
        Order.objects.prefetch_related('items__product', 'payments'),
        order_number=order_number,
        user=request.user
    )
    return render(request, 'accounts/order_detail.html', {
        'order': order,
        'order_statuses': ['PENDING', 'CONFIRMED', 'PROCESSING', 'SHIPPED', 'OUT_FOR_DELIVERY', 'DELIVERED'],
    })


@login_required
@require_POST
def order_cancel(request, order_number):
    """Cancel an order."""
    order = get_object_or_404(Order, order_number=order_number, user=request.user)

    if not order.is_cancellable:
        messages.error(request, _('This order cannot be cancelled.'))
        return redirect('orders:order_detail', order_number=order_number)

    order.status = 'CANCELLED'
    order.save(update_fields=['status'])

    # Re-stock items
    for item in order.items.select_related('product', 'variant'):
        item.product.stock += item.quantity
        item.product.save(update_fields=['stock'])
        if item.variant:
            item.variant.stock += item.quantity
            item.variant.save(update_fields=['stock'])

    # Initiate refund if payment was captured
    from apps.payments.models import Payment
    captured_payment = order.payments.filter(status='CAPTURED').first()
    if captured_payment:
        from apps.payments.tasks import initiate_refund
        initiate_refund.delay(captured_payment.id)

    messages.success(request, _('Order cancelled successfully. Refund will be processed in 5-7 business days.'))
    return redirect('orders:order_detail', order_number=order_number)


@login_required
@require_POST
def order_return_request(request, order_number):
    """Request a return."""
    order = get_object_or_404(Order, order_number=order_number, user=request.user)

    if not order.is_returnable:
        messages.error(request, _('This order is not eligible for return.'))
        return redirect('orders:order_detail', order_number=order_number)

    order.status = 'RETURN_REQUESTED'
    order.save(update_fields=['status'])
    messages.success(request, _('Return request submitted. Our team will contact you within 48 hours.'))
    return redirect('orders:order_detail', order_number=order_number)
