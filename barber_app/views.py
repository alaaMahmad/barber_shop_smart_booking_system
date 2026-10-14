from django.shortcuts import render, redirect
from django.contrib import messages
import bcrypt
from . import models

def landing_page(request):
    if 'user_id' in request.session:
        role = request.session.get('role')
        if role == 'customer':
            return redirect('customer_dashboard')
        elif role == 'barber':
            return redirect('barber_dashboard')
        elif role == 'admin':
            return redirect('admin_dashboard')
    return render(request, 'login.html')

def register(request):
    if request.method == 'POST':
        errors = models.User.objects.register_validator(request.POST)
        if errors:
            for key, value in errors.items():
                messages.error(request, value)
            return redirect('register')
        
        pw_hash = bcrypt.hashpw(request.POST['password'].encode(), bcrypt.gensalt()).decode()
        
        user = models.add_user(request.POST, pw_hash)
        request.session['user_id'] = user.id
        request.session['first_name'] = user.first_name
        request.session['role'] = user.role
        
        if user.role == 'customer':
            return redirect('customer_dashboard')
        elif user.role == 'barber':
            return redirect('barber_dashboard')
        else:
            return redirect('admin_dashboard')
            
    return render(request, 'register.html')

def login(request):
    if request.method == 'POST':
        user = models.get_user_by_email(request.POST.get('email'))
        if user and bcrypt.checkpw(request.POST['password'].encode(), user.password.encode()):
            request.session['user_id'] = user.id
            request.session['first_name'] = user.first_name
            request.session['role'] = user.role
            
            if user.role == 'customer':
                return redirect('customer_dashboard')
            elif user.role == 'barber':
                return redirect('barber_dashboard')
            else:
                return redirect('admin_dashboard')
        
        messages.error(request, "Invalid email or password.")
        return redirect('landing')
    return redirect('landing')

def logout(request):
    request.session.flush()
    return redirect('landing')

def customer_dashboard(request):
    if 'user_id' not in request.session or request.session.get('role') != 'customer':
        return redirect('landing')
    
    context = {
        'logged_user': models.get_user_by_id(request.session['user_id']),
        'services': models.Service.objects.all(),
        'barbers': models.Barber.objects.all(),
    }
    return render(request, 'dashboard_customer.html', context)

def customer_appointments(request):
    if 'user_id' not in request.session or request.session.get('role') != 'customer':
        return redirect('landing')
    return render(request, 'customer_appointments.html')

def barber_dashboard(request):
    if 'user_id' not in request.session or request.session.get('role') != 'barber':
        return redirect('landing')
    return render(request, 'dashboard_barber.html')

def admin_dashboard(request):
    if 'user_id' not in request.session or request.session.get('role') != 'admin':
        return redirect('landing')
    return render(request, 'dashboard_admin.html')