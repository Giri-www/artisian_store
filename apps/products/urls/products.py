from django.urls import path
from apps.products import views

urlpatterns = [
    path('category/<slug:slug>/', views.category_list, name='category'),
    path('<slug:slug>/', views.product_detail, name='product_detail'),
    path('artisan/<slug:slug>/', views.artisan_detail, name='artisan'),
]
