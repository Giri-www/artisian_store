from django.urls import path
from apps.products import views

app_name = 'products'

urlpatterns = [
    path('', views.homepage, name='home'),
    path('health/', views.health_check, name='health'),
]
