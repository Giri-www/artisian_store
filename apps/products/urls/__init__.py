from django.urls import include, path

from .products import urlpatterns as product_urlpatterns
from .storefront import urlpatterns as storefront_urlpatterns

app_name = 'products'

urlpatterns = [
    *storefront_urlpatterns,
    path('products/', include(product_urlpatterns)),
]
