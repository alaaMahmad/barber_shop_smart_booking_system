from django.shortcuts import render, redirect
from django.contrib import messages
import bcrypt
from . import models

def landing_page(request):
    if 'user_id' in request.session:
        return redirect('/dashboard')
    return render(request, 'barber_app/landing.html') # أو اسم قالب صفحة الترحيب لديك

def register(request):
    if request.method == 'POST':
        errors = models.User.objects.register_validator(request.POST)
        if errors:
            for key, value in errors.items():
                messages.error(request, value)
            return redirect('/')
        
        pw_hash = bcrypt.hashpw(request.POST['password'].encode(), bcrypt.gensalt()).decode()
        
        user = models.add_user(request.POST, pw_hash)
        request.session['user_id'] = user.id
        request.session['first_name'] = user.first_name
        request.session['role'] = user.role
        
        if user.role == 'customer':
            return redirect('/dashboard/customer')
        elif user.role == 'barber':
            return redirect('/dashboard/barber')
        else:
            return redirect('/dashboard/admin')
            
    return redirect('/')

def login(request):
    if request.method == 'POST':
        user = models.get_user_by_email(request.POST.get('email'))
        if user and bcrypt.checkpw(request.POST['password'].encode(), user.password.encode()):
            request.session['user_id'] = user.id
            request.session['first_name'] = user.first_name
            request.session['role'] = user.role
            
            if user.role == 'customer':
                return redirect('/dashboard/customer')
            elif user.role == 'barber':
                return redirect('/dashboard/barber')
            else:
                return redirect('/dashboard/admin')
        
        messages.error(request, "Invalid email or password.")
        return redirect('/')
    return redirect('/')

def logout(request):
    request.session.flush()
    return redirect('/')

def customer_dashboard(request):
    if 'user_id' not in request.session or request.session.get('role') != 'customer':
        return redirect('/')
    
    context = {
        'logged_user': models.get_user_by_id(request.session['user_id']),
        'services': models.Service.objects.all(),
    }
    return render(request, 'barber_app/dashboard_customer.html', context)