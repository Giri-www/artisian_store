from django.urls import path
from django.views.generic import RedirectView, TemplateView
from apps.products import views

app_name = 'products'

urlpatterns = [
    path('', views.homepage, name='home'),
    path('home/', RedirectView.as_view(pattern_name='products:home', permanent=False), name='home_redirect'),
    path('artisans/', views.artisan_list, name='artisan_list'),
    path('artisans/<slug:slug>/', views.artisan_detail, name='artisan'),
    path('docs/', TemplateView.as_view(template_name='pages/docs.html'), name='docs'),
    path('health/', views.health_check, name='health'),
]
