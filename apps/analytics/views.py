"""
Analytics dashboard views (staff/admin only).
"""
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Sum, Count, Avg
from django.db.models.functions import TruncDay, TruncMonth
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from datetime import timedelta


@staff_member_required
def dashboard(request):
    """Admin analytics dashboard."""
    now = timezone.now()
    thirty_days_ago = now - timedelta(days=30)

    from apps.orders.models import Order
    from apps.products.models import Product
    from apps.accounts.models import User

    # KPI stats
    revenue_30d = Order.objects.filter(
        status='DELIVERED', created_at__gte=thirty_days_ago
    ).aggregate(total=Sum('total'))['total'] or 0

    orders_today = Order.objects.filter(created_at__date=now.date()).count()
    new_users_30d = User.objects.filter(created_at__gte=thirty_days_ago).count()
    total_products = Product.objects.filter(status='ACTIVE').count()

    # Daily revenue chart (last 30 days)
    daily_revenue = list(
        Order.objects.filter(status='DELIVERED', created_at__gte=thirty_days_ago)
        .annotate(day=TruncDay('created_at'))
        .values('day')
        .annotate(revenue=Sum('total'), count=Count('id'))
        .order_by('day')
    )

    # Low stock products
    low_stock = list(
        Product.objects.filter(status='ACTIVE', stock__lte=10)
        .order_by('stock')
        .select_related('category')[:10]
    )

    # Recent orders
    recent_orders = Order.objects.select_related('user').prefetch_related('items')[:10]

    # Top products by revenue
    from apps.orders.models import OrderItem
    top_products = list(
        OrderItem.objects.filter(order__status='DELIVERED')
        .values('product__name', 'product__id')
        .annotate(total_sold=Sum('quantity'), total_revenue=Sum('total_price'))
        .order_by('-total_revenue')[:10]
    )

    return render(request, 'analytics/dashboard.html', {
        'revenue_30d': revenue_30d,
        'orders_today': orders_today,
        'new_users_30d': new_users_30d,
        'total_products': total_products,
        'daily_revenue': daily_revenue,
        'low_stock': low_stock,
        'recent_orders': recent_orders,
        'top_products': top_products,
    })


@staff_member_required
def revenue_chart_data(request):
    """JSON endpoint for revenue chart."""
    from apps.orders.models import Order
    days = int(request.GET.get('days', 30))
    cutoff = timezone.now() - timedelta(days=days)

    data = list(
        Order.objects.filter(status='DELIVERED', created_at__gte=cutoff)
        .annotate(day=TruncDay('created_at'))
        .values('day')
        .annotate(revenue=Sum('total'), orders=Count('id'))
        .order_by('day')
    )

    return JsonResponse({
        'labels': [d['day'].strftime('%d %b') for d in data],
        'revenue': [float(d['revenue']) for d in data],
        'orders': [d['orders'] for d in data],
    })
