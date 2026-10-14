from django.shortcuts import render, redirect
from datetime import date, datetime, timedelta
from django.contrib import messages
import bcrypt
from . import models
from django.db.models import Sum
from django.http import JsonResponse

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
            models.Barber.objects.get_or_create(
                user=user,
                defaults={'specialty': 'General Barber', 'bio': 'Professional barber.'}
            )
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
                models.Barber.objects.get_or_create(
                    user=user,
                    defaults={'specialty': 'General Barber', 'bio': 'Professional barber.'}
                )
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
    
    today = date.today()
    tomorrow = today + timedelta(days=1)
    
    context = {
        'logged_user': models.get_user_by_id(request.session['user_id']),
        'services': models.Service.objects.all(),
        'barbers': models.Barber.objects.all(),
        'min_date': today.strftime('%Y-%m-%d'),
        'max_date': tomorrow.strftime('%Y-%m-%d'),
    }
    return render(request, 'dashboard_customer.html', context)

def book_appointment(request):
    if 'user_id' not in request.session or request.session.get('role') != 'customer':
        return redirect('landing')
        
    customer = models.User.objects.get(id=request.session['user_id'])
    services = models.Service.objects.all()
    barbers = models.Barber.objects.all()
    
    today = date.today()
    tomorrow = today + timedelta(days=1)
    
    selected_barber = None
    selected_service = None
    selected_date = None
    available_slots = []
    
    # Step 1: Check available slots when customer selects barber, service, and date (GET)
    if request.method == 'GET' and 'barber_id' in request.GET and 'date' in request.GET:
        barber_id = request.GET.get('barber_id')
        service_id = request.GET.get('service_id')
        date_str = request.GET.get('date')
        
        if barber_id and service_id and date_str:
            try:
                selected_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                
                # Server-side validation for booking window (Today or Tomorrow only)
                if selected_date < today or selected_date > tomorrow:
                    messages.error(request, "Bookings are strictly restricted to Today or Tomorrow only.")
                    return redirect('customer_dashboard')

                selected_barber = models.Barber.objects.get(id=barber_id)
                selected_service = models.Service.objects.get(id=service_id)
                
                available_slots = models.get_available_time_slots(selected_barber, selected_date, selected_service.duration_minutes)
            except (models.Barber.DoesNotExist, models.Service.DoesNotExist, ValueError):
                pass

    # Step 2: Final confirmation (POST)
    elif request.method == 'POST':
        barber_id = request.POST.get('barber_id')
        service_id = request.POST.get('service_id')
        appointment_date_str = request.POST.get('date')
        start_time_str = request.POST.get('start_time')
        
        if not barber_id or not service_id or not appointment_date_str or not start_time_str:
            messages.error(request, "All booking fields are required.")
            return redirect('customer_dashboard')
            
        appointment_date = datetime.strptime(appointment_date_str, '%Y-%m-%d').date()
        
        # Server-side validation on POST
        if appointment_date < today or appointment_date > tomorrow:
            messages.error(request, "Invalid booking date selected. Only Today and Tomorrow are allowed.")
            return redirect('customer_dashboard')

        barber = models.Barber.objects.get(id=barber_id)
        service = models.Service.objects.get(id=service_id)
        start_time = datetime.strptime(start_time_str, '%H:%M').time()
        
        if not models.check_time_slot_availability(barber, appointment_date, start_time, service.duration_minutes):
            messages.error(request, "This time slot is unavailable or overlaps with a break.")
            return redirect('customer_dashboard')
            
        start_dt = datetime.combine(appointment_date, start_time)
        end_dt = start_dt + timedelta(minutes=service.duration_minutes)
        end_time = end_dt.time()
        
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
        return redirect('customer_appointments')
        
    context = {
        'logged_user': customer,
        'services': services,
        'barbers': barbers,
        'selected_barber': selected_barber,
        'selected_service': selected_service,
        'selected_date': selected_date,
        'available_slots': available_slots,
        'min_date': today.strftime('%Y-%m-%d'),
        'max_date': tomorrow.strftime('%Y-%m-%d'),
    }
    return render(request, 'dashboard_customer.html', context)

def customer_appointments(request):
    if 'user_id' not in request.session or request.session.get('role') != 'customer':
        return redirect('landing')
        
    customer = models.User.objects.get(id=request.session['user_id'])
    appointments = customer.appointments.all().order_by('date', 'start_time')
    
    context = {
        'logged_user': customer,
        'appointments': appointments,
    }
    return render(request, 'customer_appointments.html', context)

def barber_dashboard(request):
    if 'user_id' not in request.session or request.session.get('role') != 'barber':
        return redirect('landing')
    
    try:
        user = models.User.objects.get(id=request.session['user_id'])
        barber = models.Barber.objects.get(user=user)

        exceptions = models.BarberException.objects.filter(barber=barber).order_by('-date', '-start_time')
        appointments = models.Appointment.objects.filter(barber=barber).order_by('date', 'start_time')
    except (models.User.DoesNotExist, models.Barber.DoesNotExist):
        messages.error(request, "Barber profile not found.")
        return redirect('logout')
        
    context = {
        'user': user,
        'barber': barber,
        'exceptions': exceptions,
        'appointments': appointments,
    }
    return render(request, 'dashboard_barber.html', context)

def add_barber_exception(request):
    if 'user_id' not in request.session or request.session.get('role') != 'barber':
        return redirect('landing')
    
    if request.method == 'POST':
        date = request.POST.get('date')
        start_time = request.POST.get('start_time')
        end_time = request.POST.get('end_time')
        reason = request.POST.get('reason', 'Break / Time Off')
        
        if not date or not start_time or not end_time:
            messages.error(request, "Date, start time, and end time are required.")
            return redirect('barber_dashboard')
            
        try:
            barber = models.Barber.objects.get(user_id=request.session['user_id'])
            models.BarberException.objects.create(
                barber=barber,
                date=date,
                start_time=start_time,
                end_time=end_time,
                reason=reason
            )
            messages.success(request, "Time off added successfully!")
        except models.Barber.DoesNotExist:
            messages.error(request, "Barber profile not found.")
            
    return redirect('barber_dashboard')

def admin_dashboard(request):
    if 'user_id' not in request.session or request.session.get('role') != 'admin':
        return redirect('landing')
    
    services = models.Service.objects.all()
    barbers = models.Barber.objects.all()
    total_bookings = models.Appointment.objects.count()
    active_barbers_count = barbers.count()
    confirmed_appointments = models.Appointment.objects.filter(status='Confirmed')
    estimated_revenue = sum(app.service.price for app in confirmed_appointments)
    
    context = {
        'services': services,
        'barbers': barbers,
        'total_bookings': total_bookings,
        'active_barbers_count': active_barbers_count,
        'estimated_revenue': estimated_revenue,
    }
    return render(request, 'dashboard_admin.html', context)

def add_service_admin(request):
    if 'user_id' not in request.session or request.session.get('role') != 'admin':
        return redirect('landing')
    
    if request.method == 'POST':
        name = request.POST.get('name')
        price = request.POST.get('price')
        duration = request.POST.get('duration_minutes')
        description = request.POST.get('description', '')
        
        if not name or not price or not duration:
            messages.error(request, "All required fields must be filled.")
            return redirect('admin_dashboard')
            
        models.Service.objects.create(
            name=name,
            price=price,
            duration_minutes=duration,
            description=description
        )
        messages.success(request, "Service added successfully!")
    return redirect('admin_dashboard')

def add_barber_admin(request):
    if 'user_id' not in request.session or request.session.get('role') != 'admin':
        return redirect('landing')
    
    if request.method == 'POST':
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        password = request.POST.get('password')
        specialty = request.POST.get('specialty', 'Professional Barber')
        bio = request.POST.get('bio', 'Professional barber at Classic Cuts.')
        
        if not first_name or not last_name or not email or not password:
            messages.error(request, "All required fields for the barber must be filled.")
            return redirect('admin_dashboard')
            
        if models.User.objects.filter(email=email).exists():
            messages.error(request, "Email already exists for another user.")
            return redirect('admin_dashboard')
            
        pw_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
        
        user = models.User.objects.create(
            first_name=first_name,
            last_name=last_name,
            email=email,
            password=pw_hash,
            role='barber'
        )
        
        models.Barber.objects.create(
            user=user,
            specialty=specialty,
            bio=bio
        )
        
        messages.success(request, "Barber added successfully!")
    return redirect('admin_dashboard')

def get_available_slots_ajax(request):
    barber_id = request.GET.get('barber_id')
    date_str = request.GET.get('date')
    service_id = request.GET.get('service_id')
    
    if not barber_id or not date_str or not service_id:
        return JsonResponse({'slots': []})
        
    try:
        barber = models.Barber.objects.get(id=barber_id)
        service = models.Service.objects.get(id=service_id)
        appointment_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        
        available_slots = models.get_available_time_slots(barber, appointment_date, service.duration_minutes)
        
        return JsonResponse({'slots': available_slots})
    except (models.Barber.DoesNotExist, models.Service.DoesNotExist, ValueError):
        return JsonResponse({'slots': []})