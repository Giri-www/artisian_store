"""
Checkout views: address, delivery, payment, confirmation.
"""
import json
import logging
from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from apps.accounts.forms import AddressForm
from apps.accounts.models import Address
from apps.orders.cart import get_or_create_cart, validate_coupon
from apps.orders.models import Order
from apps.orders.services import create_order_from_cart, OutOfStockError
from apps.payments.razorpay_client import create_razorpay_order

logger = logging.getLogger(__name__)


@login_required
def checkout_address(request):
    """Step 1: Select or add delivery address."""
    cart = get_or_create_cart(request)
    if not cart.items.exists():
        return redirect('orders:cart')

    addresses = request.user.addresses.all()

    if request.method == 'POST':
        address_id = request.POST.get('address_id')
        if address_id:
            address = get_object_or_404(Address, id=address_id, user=request.user)
        else:
            form = AddressForm(request.POST)
            if form.is_valid():
                address = form.save(commit=False)
                address.user = request.user
                address.save()
            else:
                return render(request, 'pages/checkout/address.html', {
                    'addresses': addresses,
                    'form': form,
                    'cart': cart,
                })

        request.session['checkout_address_id'] = address.id
        return redirect('orders:checkout_delivery')

    form = AddressForm()
    return render(request, 'pages/checkout/address.html', {
        'addresses': addresses,
        'form': form,
        'cart': cart,
    })


@login_required
def checkout_delivery(request):
    """Step 2: Select delivery speed."""
    cart = get_or_create_cart(request)
    address_id = request.session.get('checkout_address_id')
    if not address_id or not cart.items.exists():
        return redirect('orders:checkout_address')

    address = get_object_or_404(Address, id=address_id, user=request.user)

    # Shipping options
    from django.conf import settings
    subtotal = cart.get_subtotal()
    shipping_options = [
        {
            'id': 'standard',
            'name': 'Standard Delivery',
            'description': '5-7 business days',
            'charge': Decimal('0') if subtotal >= settings.FREE_SHIPPING_THRESHOLD else settings.DEFAULT_SHIPPING_CHARGE,
        },
        {
            'id': 'express',
            'name': 'Express Delivery',
            'description': '2-3 business days',
            'charge': Decimal('99.00'),
        },
    ]

    if request.method == 'POST':
        delivery_option = request.POST.get('delivery_option', 'standard')
        request.session['checkout_delivery_option'] = delivery_option
        return redirect('orders:checkout_payment')

    return render(request, 'pages/checkout/delivery.html', {
        'cart': cart,
        'address': address,
        'shipping_options': shipping_options,
        'subtotal': subtotal,
    })


@login_required
def checkout_payment(request):
    """Step 3: Create Razorpay order and render payment page."""
    cart = get_or_create_cart(request)
    address_id = request.session.get('checkout_address_id')
    if not address_id or not cart.items.exists():
        return redirect('orders:checkout_address')

    address = get_object_or_404(Address, id=address_id, user=request.user)

    # Apply coupon if stored in session
    coupon_code = request.session.get('checkout_coupon_code', '')
    coupon = None
    discount = Decimal('0')
    if coupon_code:
        result = validate_coupon(coupon_code, request.user, cart.get_subtotal())
        if result['valid']:
            coupon = result['coupon']
            discount = result['discount']

    try:
        order = create_order_from_cart(
            cart=cart,
            user=request.user,
            shipping_address=address.to_dict(),
            billing_address=address.to_dict(),
            coupon=coupon,
        )
    except OutOfStockError as e:
        from django.contrib import messages
        messages.error(request, str(e))
        return redirect('orders:cart')
    except ValueError as e:
        return redirect('orders:cart')

    # Create Razorpay order
    try:
        payment_data = create_razorpay_order(order)
    except Exception as e:
        logger.exception('Failed to create Razorpay order for order %s: %s', order.order_number, e)
        from django.contrib import messages
        messages.error(request, 'Payment initialization failed. Please try again.')
        order.delete()  # Rollback order
        return redirect('orders:checkout_address')

    # Clean up session
    for key in ['checkout_address_id', 'checkout_delivery_option', 'checkout_coupon_code']:
        request.session.pop(key, None)

    return render(request, 'pages/checkout/payment.html', {
        'order': order,
        'payment_data': payment_data,
        'address': address,
    })


@login_required
def checkout_confirmation(request, order_number):
    """Step 4: Order confirmation page."""
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    return render(request, 'pages/checkout/confirmation.html', {'order': order})
