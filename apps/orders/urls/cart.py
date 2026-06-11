from django.urls import path
from apps.orders.views.cart_views import (
    cart_page, cart_drawer, cart_add, cart_update, cart_remove, coupon_apply
)

app_name = 'orders'

urlpatterns = [
    path('', cart_page, name='cart'),
    path('drawer/', cart_drawer, name='cart_drawer'),
    path('add/<int:product_id>/', cart_add, name='cart_add'),
    path('update/<int:item_id>/', cart_update, name='cart_update'),
    path('remove/<int:item_id>/', cart_remove, name='cart_remove'),
    path('coupon/', coupon_apply, name='coupon_apply'),
]
