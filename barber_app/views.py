from django.shortcuts import render

def index(request):
    return render(request, 'login_register.html')

def customer_dashboard(request):
    return render(request, 'dashboard_customer.html')