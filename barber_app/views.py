from django.shortcuts import render

def login_view(request):
    return render(request, 'login.html')

def register_view(request):
    return render(request, 'register.html')

def customer_dashboard(request):
    return render(request, 'dashboard_customer.html')

def barber_dashboard(request):
    return render(request, 'dashboard_barber.html')

def admin_dashboard(request):
    return render(request, 'dashboard_admin.html')

def customer_appointments(request):
    return render(request, 'customer_appointments.html')