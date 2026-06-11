from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('login/', views.request_otp_view, name='login'),
    path('verify/', views.verify_otp_view, name='verify_otp'),
    path('complete-profile/', views.complete_profile_view, name='complete_profile'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.account_dashboard, name='dashboard'),
    path('profile/', views.profile_view, name='profile'),
    path('profile/phone/', views.phone_change_request_view, name='phone_change_request'),
    path('profile/phone/verify/', views.phone_change_verify_view, name='phone_change_verify'),
    path('addresses/', views.address_list, name='addresses'),
    path('addresses/add/', views.address_add, name='address_add'),
    path('addresses/<int:pk>/edit/', views.address_edit, name='address_edit'),
    path('addresses/<int:pk>/delete/', views.address_delete, name='address_delete'),
    path('addresses/<int:pk>/set-default/', views.address_set_default, name='address_set_default'),
]
