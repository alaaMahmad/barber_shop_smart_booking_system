from django.shortcuts import render, redirect
from datetime import date, datetime, timedelta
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

def book_appointment(request):
    if request.method == 'POST':
        # Retrieve form data submitted by the customer
        customer_id = request.session.get('user_id')
        barber_id = request.POST.get('barber_id')
        service_id = request.POST.get('service_id')
        appointment_date_str = request.POST.get('date')
        start_time_str = request.POST.get('start_time')
        
        # Basic validation for required fields
        if not barber_id or not service_id or not appointment_date_str or not start_time_str:
            messages.error(request, "All booking fields are required.")
            return redirect('customer_dashboard')
            
        customer = models.User.objects.get(id=customer_id)
        barber = models.Barber.objects.get(id=barber_id)
        service = models.Service.objects.get(id=service_id)
        
        appointment_date = datetime.strptime(appointment_date_str, '%Y-%m-%d').date()
        start_time = datetime.strptime(start_time_str, '%H:%M').time()
        
        # Check if the time slot is available using our helper function from models
        if not models.check_time_slot_availability(barber, appointment_date, start_time, service.duration_minutes):
            messages.error(request, "This time slot is already booked or overlaps with another appointment.")
            return redirect('customer_dashboard')
            
        # Calculate end time
        start_dt = datetime.combine(appointment_date, start_time)
        end_dt = start_dt + timedelta(minutes=service.duration_minutes)
        end_time = end_dt.time()
        
        # Create and save the new appointment in MySQL
        models.Appointment.objects.create(
            customer=customer,
            barber=barber,
            service=service,
            date=appointment_date,
            start_time=start_time,
            end_time=end_time,
            status='Confirmed'
        )
        
        messages.success(request, "Appointment booked successfully!")
        return redirect('customer_dashboard')
        
    return redirect('customer_dashboard')

def customer_appointments(request):
    if 'user_id' not in request.session or request.session.get('role') != 'customer':
        return redirect('landing')
        
    customer = models.User.objects.get(id=request.session['user_id'])
    # Fetch appointments linked to this customer using the related_name
    appointments = customer.appointments.all().order_by('date', 'start_time')
    
    context = {
        'logged_user': customer,
        'appointments': appointments,
    }
    return render(request, 'customer_appointments.html', context)


def dashboard_barber(request):
    # Check if the barber is logged in via session
    if 'barber_id' not in request.session:
        return redirect('login')
    
    barber = models.Barber.objects.get(id=request.session['barber_id'])
    appointments = models.Appointment.objects.filter(barber=barber).order_by('date', 'start_time')
    
    context = {
        'barber': barber,
        'appointments': appointments,
    }
    return render(request, 'dashboard_barber.html', context)

def add_barber_exception(request):
    if 'barber_id' not in request.session:
        return redirect('login')
    
    if request.method == 'POST':
        barber = models.Barber.objects.get(id=request.session['barber_id'])
        date = request.POST.get('date')
        start_time = request.POST.get('start_time')
        end_time = request.POST.get('end_time')
        reason = request.POST.get('reason', '')
        
        models.BarberException.objects.create(
            barber=barber,
            date=date,
            start_time=start_time,
            end_time=end_time,
            reason=reason
        )
        return redirect('dashboard_barber')
        
    return redirect('dashboard_barber')