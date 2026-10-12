from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('customer/dashboard/', views.customer_dashboard, name='customer_dashboard'),
    path('barber/dashboard/', views.barber_dashboard, name='barber_dashboard'),
    path('admin-panel/dashboard/', views.admin_dashboard, name='admin_dashboard'),
]