from django.urls import path
from . import views

app_name = 'shipping'

urlpatterns = [
    path('serviceability/', views.check_serviceability, name='serviceability'),
]
