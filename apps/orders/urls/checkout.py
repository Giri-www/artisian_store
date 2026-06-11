from django.urls import path
from apps.orders.views.checkout_views import (
    checkout_address, checkout_delivery, checkout_payment, checkout_confirmation
)

app_name = 'orders'

urlpatterns = [
    path('', checkout_address, name='checkout_address'),
    path('delivery/', checkout_delivery, name='checkout_delivery'),
    path('payment/', checkout_payment, name='checkout_payment'),
    path('confirmation/<str:order_number>/', checkout_confirmation, name='checkout_confirmation'),
]
