from django.urls import path
from apps.orders.views.order_views import (
    order_list, order_detail, order_cancel, order_return_request
)

app_name = 'orders'

urlpatterns = [
    path('', order_list, name='order_list'),
    path('<str:order_number>/', order_detail, name='order_detail'),
    path('<str:order_number>/cancel/', order_cancel, name='order_cancel'),
    path('<str:order_number>/return/', order_return_request, name='order_return'),
]
