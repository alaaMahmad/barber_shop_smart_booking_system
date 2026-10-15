from django.shortcuts import render, redirect
from datetime import date, datetime, timedelta, time
from django.contrib import messages
import bcrypt
from . import models
from django.db.models import Sum
from django.http import JsonResponse
from google import genai
import os
from django.utils import timezone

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
        action = request.POST.get('action')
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
            
            if exc_date < today:
                messages.error(request, "Cannot schedule time off or breaks for past dates.")
                return redirect('barber_dashboard')
                
            if exc_date == today and start_time <= now.time():
                messages.error(request, "Cannot schedule a break for a past hour today.")
                return redirect('barber_dashboard')
                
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
        
        current_dt = datetime.combine(selected_date, time(12, 0))
        closing_dt = datetime.combine(selected_date, time(23, 30))
        
        while current_dt <= closing_dt:
            if not is_today or current_dt.time() > now.time():
                start_slots.append({
                    'value': current_dt.strftime('%H:%M'),
                    'display': current_dt.strftime('%I:%M %p')
                })
            current_dt += timedelta(minutes=30)
            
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
    """Handle adding new services by admin using models helper."""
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
            
        models.create_service(name, price, duration, description)
        messages.success(request, "Service added successfully!")
    return redirect('admin_dashboard')

def edit_service_admin(request, service_id):
    """Handle editing an existing service by admin using models helper."""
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
            
        try:
            models.update_service(service_id, name, price, duration, description)
            messages.success(request, "Service updated successfully!")
        except models.Service.DoesNotExist:
            messages.error(request, "Service not found.")
            
    return redirect('admin_dashboard')

def delete_service_admin(request, service_id):
    """Handle deleting a service by admin using models helper."""
    if 'user_id' not in request.session or request.session.get('role') != 'admin':
        return redirect('landing')
        
    try:
        models.delete_service(service_id)
        messages.success(request, "Service deleted successfully!")
    except models.Service.DoesNotExist:
        messages.error(request, "Service not found.")
        
    return redirect('admin_dashboard')

def add_barber_admin(request):
    """Handle adding new barbers by admin using models helper."""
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
        models.create_barber(first_name, last_name, email, pw_hash, specialty, bio)
        
        messages.success(request, "Barber added successfully!")
    return redirect('admin_dashboard')

def edit_barber_admin(request, barber_id):
    """Handle editing an existing barber by admin using models helper."""
    if 'user_id' not in request.session or request.session.get('role') != 'admin':
        return redirect('landing')
        
    if request.method == 'POST':
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        specialty = request.POST.get('specialty', 'Professional Barber')
        bio = request.POST.get('bio', '')
        
        if not first_name or not last_name or not email:
            messages.error(request, "All required fields must be filled.")
            return redirect('admin_dashboard')
            
        try:
            models.update_barber(barber_id, first_name, last_name, email, specialty, bio)
            messages.success(request, "Barber updated successfully!")
        except models.Barber.DoesNotExist:
            messages.error(request, "Barber not found.")
            
    return redirect('admin_dashboard')

def delete_barber_admin(request, barber_id):
    """Handle deleting a barber by admin using models helper."""
    if 'user_id' not in request.session or request.session.get('role') != 'admin':
        return redirect('landing')
        
    try:
        models.delete_barber(barber_id)
        messages.success(request, "Barber deleted successfully!")
    except models.Barber.DoesNotExist:
        messages.error(request, "Barber not found.")
        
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

def chatbot_query_ajax(request):
    """Handle AI Chatbot queries using Google GenAI with dynamic database services, barbers, and real-time available slots."""
    if request.method == 'GET':
        query = request.GET.get('q', '').strip()
        customer_name = request.session.get('first_name', 'Customer')
        
        if not query:
            return JsonResponse({'reply': f"Hello {customer_name}! How can I assist you with your haircut or booking today?"})
            
        db_services = models.Service.objects.all()
        services_list_str = ", ".join([f"{s.name} (${s.price}, {s.duration_minutes} mins)" for s in db_services]) if db_services else "No services currently listed."
        
        db_barbers = models.Barber.objects.all()
        barbers_names = ", ".join([f"{b.user.first_name} {b.user.last_name}".strip() or b.user.email for b in db_barbers]) if db_barbers else "No barbers available."
        
        now = timezone.localtime(timezone.now())
        today = now.date()
        tomorrow = today + timedelta(days=1)
        
        availability_summary = []
        try:
            for target_date in [today, tomorrow]:
                date_str = target_date.strftime("%Y-%m-%d")
                for barber in db_barbers:
                    barber_name = f"{barber.user.first_name} {barber.user.last_name}".strip() or barber.user.email
                    slots = models.get_available_time_slots(barber, target_date, 30)
                    if slots:
                        slots_str = ", ".join(slots[:5])
                        availability_summary.append(f"{barber_name} on {date_str}: {slots_str}")
        except Exception as slot_err:
            print(f"DEBUG SLOT CALCULATION EXCEPTION: {slot_err}")

        availability_context = " | ".join(availability_summary) if availability_summary else "No slots available."
        
        api_key = os.environ.get("GEMINI_API_KEY")
        reply = None
        
        if api_key:
            try:
                client = genai.Client(api_key=api_key)
                
                system_instruction = (
                    f"You are the official AI Assistant for 'Classic Cuts' barber shop located in Palestine, Qalqilya, Syouria, Downtown. "
                    f"Customer name: {customer_name}. "
                    f"Working hours: Daily from 12:00 PM to 12:00 AM (Midnight). "
                    f"Services (strictly from database): {services_list_str}. "
                    f"Barbers and open slots (excluding breaks/exceptions): {availability_context}. "
                    f"Booking policy: Bookings are restricted strictly to Today or Tomorrow only. "
                    f"Payment policy: Cash payment only at the shop. "
                    f"If asked about anything outside the barber shop scope, politely inform the user that you can only assist with Classic Cuts services, hours, barbers, and bookings. "
                    f"Be polite, professional, and answer using the real-time slot and database data provided."
                )
                
                response = client.models.generate_content(
                    model='gemini-1.5-flash',
                    contents=query,
                    config={'system_instruction': system_instruction}
                )
                
                if response and response.text:
                    reply = response.text
            except Exception as e:
                print(f"DEBUG GEMINI API EXCEPTION: {e}")
                
        if not reply:
            q_lower = query.lower()
            if any(word in q_lower for word in ['pay', 'payment', 'cash', 'card', 'visa']):
                reply = "We accept cash payments only at the shop."
            elif any(word in q_lower for word in ['location', 'address', 'where is the shop', 'exact address']):
                reply = "Classic Cuts is located in Palestine, Qalqilya, Syouria, Downtown. You can book your appointment online anytime!"
            elif any(word in q_lower for word in ['dashboard', 'view', 'cancel', 'manage', 'appointments']):
                reply = "You can view and manage your appointments directly from your Customer Dashboard."
            elif any(word in q_lower for word in ['register', 'signup', 'login', 'account', 'sign up']):
                reply = "You can easily register or log in from the main landing page to access your dashboard."
            elif any(word in q_lower for word in ['barber', 'slot', 'available', 'time', 'who', 'ahmad', 'free']):
                reply = f"Here are our available barbers and open slots (breaks excluded): {availability_context}. You can book directly from your dashboard!"
            elif any(word in q_lower for word in ['hour', 'open', 'when', 'close', 'morning', 'friday', 'weekend']):
                reply = "Our working hours are daily from 12:00 PM to 12:00 AM (Midnight)."
            elif any(word in q_lower for word in ['service', 'haircut', 'price', 'beard', 'trim', 'facial', 'fee', 'charge']):
                reply = f"Our current available services from our database are: {services_list_str}."
            elif any(word in q_lower for word in ['next week', 'next month', 'tomorrow', 'book an appointment', 'past']):
                reply = "Bookings and appointments are strictly restricted to Today or Tomorrow only. You can view and manage your appointments directly from your Customer Dashboard."
            else:
                reply = "I am the official assistant for Classic Cuts barber shop. I can only assist you with inquiries related to our grooming services, working hours, available barbers, and booking policies. How can I help you with your next haircut or appointment today?"
                
        return JsonResponse({'reply': reply})
        
    return JsonResponse({'reply': "Invalid request method."})