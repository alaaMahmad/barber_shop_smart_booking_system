from django.urls import path
from . import views

urlpatterns = [
    path('', views.register_view, name='home_register'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('customer/dashboard/', views.customer_dashboard, name='customer_dashboard'),
    path('customer/appointments/', views.customer_appointments, name='customer_appointments'),
    path('admin-panel/dashboard/', views.admin_dashboard, name='admin_dashboard'),
]