from django.shortcuts import render, redirect
from datetime import date, datetime, timedelta, time
from django.contrib import messages
import bcrypt
from . import models
from django.db.models import Sum
from django.http import JsonResponse

def landing_page(request):
    """Handle landing page and role-based redirection."""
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
    """Handle user registration and validation."""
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
    """Handle user login authentication."""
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
    """Clear session and log out user."""
    request.session.flush()
    return redirect('landing')

def customer_dashboard(request):
    """Render customer dashboard with date constraints."""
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
    """Handle appointment booking workflow (GET slots and POST create)."""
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
    
    # Step 1: Filter available slots (GET)
    if request.method == 'GET' and 'barber_id' in request.GET and 'date' in request.GET:
        barber_id = request.GET.get('barber_id')
        service_id = request.GET.get('service_id')
        date_str = request.GET.get('date')
        
        if barber_id and service_id and date_str:
            try:
                selected_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                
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
        
        # Create appointment with Pending status by default
        models.Appointment.objects.create(
            customer=customer,
            barber=barber,
            service=service,
            date=appointment_date,
            start_time=start_time,
            end_time=end_time,
            status='Pending'
        )
        
        messages.success(request, "Appointment requested successfully! Waiting for barber approval.")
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
    """Render customer appointments list."""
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
    """Render barber dashboard with minimum date configuration."""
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
        
    today = date.today()
    
    context = {
        'user': user,
        'barber': barber,
        'exceptions': exceptions,
        'appointments': appointments,
        'min_date': today.strftime('%Y-%m-%d'),
    }
    return render(request, 'dashboard_barber.html', context)

def update_appointment_status(request, appt_id):
    """Allow barber to approve or cancel appointments."""
    if 'user_id' not in request.session or request.session.get('role') != 'barber':
        return redirect('landing')
        
    if request.method == 'POST':
        action = request.POST.get('action') # 'confirm' or 'cancel'
        try:
            barber = models.Barber.objects.get(user_id=request.session['user_id'])
            appt = models.Appointment.objects.get(id=appt_id, barber=barber)
            
            if action == 'confirm':
                appt.status = 'Confirmed'
                messages.success(request, f"Appointment for {appt.customer.first_name} confirmed successfully!")
            elif action == 'cancel':
                appt.status = 'Cancelled'
                messages.success(request, f"Appointment for {appt.customer.first_name} has been cancelled.")
            appt.save()
        except (models.Barber.DoesNotExist, models.Appointment.DoesNotExist):
            messages.error(request, "Appointment not found.")
            
    return redirect('barber_dashboard')

def add_barber_exception(request):
    """Handle adding barber time off / breaks with strict validation."""
    if 'user_id' not in request.session or request.session.get('role') != 'barber':
        return redirect('landing')
    
    if request.method == 'POST':
        date_str = request.POST.get('date')
        start_time_str = request.POST.get('start_time')
        end_time_str = request.POST.get('end_time')
        reason = request.POST.get('reason', 'Break / Time Off')
        
        if not date_str or not start_time_str or not end_time_str:
            messages.error(request, "Date, start time, and end time are required.")
            return redirect('barber_dashboard')
            
        try:
            exc_date = datetime.strptime(date_str, '%Y-%m-%d').date()
            start_time = datetime.strptime(start_time_str, '%H:%M').time()
            
            if end_time_str == '00:00':
                end_time = time(23, 59)
            else:
                end_time = datetime.strptime(end_time_str, '%H:%M').time()
            
            today = date.today()
            now = datetime.now()
            
            # Validate past date restriction
            if exc_date < today:
                messages.error(request, "Cannot schedule time off or breaks for past dates.")
                return redirect('barber_dashboard')
                
            # Validate past time restriction for today
            if exc_date == today and start_time <= now.time():
                messages.error(request, "Cannot schedule a break for a past hour today.")
                return redirect('barber_dashboard')
                
            # Validate start time precedes end time
            if start_time >= end_time:
                messages.error(request, "End time must be after start time.")
                return redirect('barber_dashboard')

            barber = models.Barber.objects.get(user_id=request.session['user_id'])
            models.BarberException.objects.create(
                barber=barber,
                date=exc_date,
                start_time=start_time,
                end_time=end_time if end_time != time(23, 59) else time(0, 0),
                reason=reason
            )
            messages.success(request, "Time off added successfully!")
        except (models.Barber.DoesNotExist, ValueError):
            messages.error(request, "Invalid data provided.")
            
    return redirect('barber_dashboard')

def get_barber_exception_slots_ajax(request):
    """AJAX endpoint to return dynamic time slots based on selected date for breaks."""
    date_str = request.GET.get('date')
    if not date_str:
        return JsonResponse({'start_slots': [], 'end_slots': []})
        
    try:
        selected_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        today = date.today()
        now = datetime.now()
        is_today = (selected_date == today)
        
        start_slots = []
        end_slots = []
        
        # Generate start time slots (12:00 PM to 11:30 PM)
        current_dt = datetime.combine(selected_date, time(12, 0))
        closing_dt = datetime.combine(selected_date, time(23, 30))
        
        while current_dt <= closing_dt:
            # If today, exclude past hours; if future, show all
            if not is_today or current_dt.time() > now.time():
                start_slots.append({
                    'value': current_dt.strftime('%H:%M'),
                    'display': current_dt.strftime('%I:%M %p')
                })
            current_dt += timedelta(minutes=30)
            
        # Generate end time slots (12:30 PM to 11:30 PM)
        end_current_dt = datetime.combine(selected_date, time(12, 30))
        end_closing_dt = datetime.combine(selected_date, time(23, 59))
        
        while end_current_dt <= end_closing_dt:
            if not is_today or end_current_dt.time() > now.time():
                end_slots.append({
                    'value': end_current_dt.strftime('%H:%M'),
                    'display': end_current_dt.strftime('%I:%M %p')
                })
            end_current_dt += timedelta(minutes=30)
            
        end_slots.append({
            'value': '00:00',
            'display': '12:00 AM (Midnight)'
        })
        
        return JsonResponse({'start_slots': start_slots, 'end_slots': end_slots})
    except ValueError:
        return JsonResponse({'start_slots': [], 'end_slots': []})

def delete_barber_exception(request, exc_id):
    """Allow barber to delete/cancel a scheduled break or time off."""
    if 'user_id' not in request.session or request.session.get('role') != 'barber':
        return redirect('landing')
        
    try:
        barber = models.Barber.objects.get(user_id=request.session['user_id'])
        exception = models.BarberException.objects.get(id=exc_id, barber=barber)
        exception.delete()
        messages.success(request, "Time off / break cancelled successfully! Slots are now available.")
    except (models.Barber.DoesNotExist, models.BarberException.DoesNotExist):
        messages.error(request, "Time off record not found.")
        
    return redirect('barber_dashboard')


def admin_dashboard(request):
    """Render admin dashboard with calculated revenue from confirmed appointments."""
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
    """Handle adding new services by admin."""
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
    """Handle adding new barbers by admin."""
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
    """AJAX endpoint to fetch available customer appointment slots dynamically."""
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