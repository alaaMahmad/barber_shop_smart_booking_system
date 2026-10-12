from django.shortcuts import render

def index(request):
    return render(request, 'login_register.html')

def customer_dashboard(request):
    return render(request, 'dashboard_customer.html')

def barber_dashboard(request):
    return render(request, 'dashboard_barber.html')

def admin_dashboard(request):
    return render(request, 'dashboard_admin.html')