"""Reviews views."""
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_POST
from django.utils.translation import gettext_lazy as _

from apps.products.models import Product
from .models import Review


@login_required
@require_POST
def add_review(request, product_slug):
    product = get_object_or_404(Product, slug=product_slug, status='ACTIVE')

    # Check for existing review
    if Review.objects.filter(product=product, user=request.user).exists():
        if request.headers.get('HX-Request'):
            return render(request, 'reviews/partials/review_error.html',
                          {'error': 'You have already reviewed this product.'})
        return redirect('products:product_detail', slug=product_slug)

    try:
        rating = int(request.POST.get('rating', 0))
        if rating < 1 or rating > 5:
            raise ValueError
    except (ValueError, TypeError):
        if request.headers.get('HX-Request'):
            return render(request, 'reviews/partials/review_error.html',
                          {'error': 'Please select a rating between 1 and 5.'})
        return redirect('products:product_detail', slug=product_slug)

    title = request.POST.get('title', '').strip()[:120]
    body = request.POST.get('body', '').strip()

    # Check verified purchase
    from apps.orders.models import OrderItem
    order_item = OrderItem.objects.filter(
        order__user=request.user,
        product=product,
        order__status='DELIVERED'
    ).first()

    review = Review.objects.create(
        product=product,
        user=request.user,
        order_item=order_item,
        rating=rating,
        title=title,
        body=body,
        is_verified_purchase=bool(order_item),
    )

    if request.headers.get('HX-Request'):
        return render(request, 'reviews/partials/review_card.html', {'review': review})

    return redirect('products:product_detail', slug=product_slug)


def review_list(request, product_slug):
    """Paginated reviews for a product (HTMX)."""
    product = get_object_or_404(Product, slug=product_slug)
    reviews = product.reviews.filter(is_approved=True).select_related('user')
    paginator = Paginator(reviews, 10)
    page = paginator.get_page(request.GET.get('page', 1))
    return render(request, 'reviews/partials/review_list.html', {'reviews': page, 'product': product})
