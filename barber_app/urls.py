from django.urls import path
from . import views

urlpatterns = [
    path('', views.landing_page, name='landing'),
    path('register/', views.register, name='register'),
    path('login/', views.login, name='login'),
    path('logout/', views.logout, name='logout'),
    path('dashboard/customer/', views.customer_dashboard, name='customer_dashboard'),
    path('book/appointment/', views.book_appointment, name='book_appointment'),
    path('customer/appointments/', views.customer_appointments, name='customer_appointments'),
    path('barber/dashboard/', views.barber_dashboard, name='barber_dashboard'),
    path('dashboard/barber/exception/add/', views.add_barber_exception, name='add_barber_exception'),
    path('dashboard/barber/appointment/<int:appt_id>/update/', views.update_appointment_status, name='update_appointment_status'),
    path('dashboard/admin/', views.admin_dashboard, name='admin_dashboard'),
    path('dashboard/admin/service/add/', views.add_service_admin, name='add_service_admin'),
    path('dashboard/admin/service/<int:service_id>/edit/', views.edit_service_admin, name='edit_service_admin'),
    path('dashboard/admin/service/<int:service_id>/delete/', views.delete_service_admin, name='delete_service_admin'),
    path('dashboard/admin/barber/add/', views.add_barber_admin, name='add_barber_admin'),
    path('dashboard/admin/barber/<int:barber_id>/edit/', views.edit_barber_admin, name='edit_barber_admin'),
    path('dashboard/admin/barber/<int:barber_id>/delete/', views.delete_barber_admin, name='delete_barber_admin'),
    path('ajax/get_slots/', views.get_available_slots_ajax, name='get_available_slots_ajax'),
    path('ajax/barber/exception-slots/', views.get_barber_exception_slots_ajax, name='get_barber_exception_slots_ajax'),
    path('barber/exception/delete/<int:exc_id>/', views.delete_barber_exception, name='delete_barber_exception'),
    path('ajax/chatbot/query/', views.chatbot_query_ajax, name='chatbot_query_ajax'),
]