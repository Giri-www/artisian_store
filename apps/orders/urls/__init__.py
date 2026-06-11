from django.urls import include, path

from .cart import urlpatterns as cart_urlpatterns
from .checkout import urlpatterns as checkout_urlpatterns
from .orders import urlpatterns as order_urlpatterns

app_name = 'orders'

urlpatterns = [
    path('cart/', include(cart_urlpatterns)),
    path('checkout/', include(checkout_urlpatterns)),
    path('orders/', include(order_urlpatterns)),
]
