from django.urls import path
from . import views

app_name = 'analytics'

urlpatterns = [
    path('dashboard/', views.dashboard, name='dashboard'),
    path('api/revenue/', views.revenue_chart_data, name='revenue_chart'),
]
