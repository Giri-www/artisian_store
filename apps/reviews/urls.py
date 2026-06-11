from django.urls import path
from . import views

app_name = 'reviews'

urlpatterns = [
    path('<slug:product_slug>/add/', views.add_review, name='add'),
    path('<slug:product_slug>/list/', views.review_list, name='list'),
]
