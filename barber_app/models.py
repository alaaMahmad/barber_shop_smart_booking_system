from django.db import models
import re
import bcrypt
from datetime import datetime, timedelta, time

class UserManager(models.Manager):
    def register_validator(self, postData):
        errors = {}
        EMAIL_REGEX = re.compile(r'^[a-zA-Z0-9.+_-]+@[a-zA-Z0-9._-]+\.[a-zA-Z]+$')
        
        if not postData.get('first_name') or not postData.get('last_name') or not postData.get('email') or not postData.get('password'):
            errors["required"] = "All fields are required."
        
        if len(postData.get('first_name', '')) < 2:
            errors["first_name"] = "First name should be at least 2 characters."
            
        if len(postData.get('last_name', '')) < 2:
            errors["last_name"] = "Last name should be at least 2 characters."
            
        if not EMAIL_REGEX.match(postData.get('email', '')):
            errors["email"] = "Email must be a valid email."

        if User.objects.filter(email=postData.get('email')).exists():
            errors["email_exists"] = "Account email already exists."
            
        if len(postData.get('password', '')) < 8:
            errors["password_len"] = "Password minimum 8 characters."
            
        if postData.get('password') != postData.get('confirm_password'):
            errors["pw_match"] = "Password and Confirm Password must match."
            
        return errors

class User(models.Model):
    ROLE_CHOICES = (
        ('customer', 'Customer'),
        ('barber', 'Barber'),
        ('admin', 'Admin'),
    )
    first_name = models.CharField(max_length=45)
    last_name = models.CharField(max_length=45)
    email = models.EmailField(max_length=255)
    password = models.CharField(max_length=255)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='customer')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    objects = UserManager()

class Barber(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="barber_profile")
    bio = models.TextField(blank=True)
    specialty = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

class Service(models.Model):
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=6, decimal_places=2)
    duration_minutes = models.IntegerField(default=30)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

class Appointment(models.Model):
    customer = models.ForeignKey(User, related_name="appointments", on_delete=models.CASCADE)
    barber = models.ForeignKey(Barber, related_name="appointments", on_delete=models.CASCADE)
    service = models.ForeignKey(Service, related_name="appointments", on_delete=models.CASCADE)
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    status = models.CharField(max_length=20, default='Confirmed')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

class BarberException(models.Model):
    barber = models.ForeignKey(Barber, related_name="exceptions", on_delete=models.CASCADE)
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    reason = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.barber.user.first_name} - {self.date} ({self.start_time} to {self.end_time})"

# Helper Functions
def add_user(data, pw_hash):
    return User.objects.create(
        first_name=data['first_name'],
        last_name=data['last_name'],
        email=data['email'],
        password=pw_hash,
        role=data.get('role', 'customer')
    )

def get_user_by_email(email):
    users = User.objects.filter(email=email)
    return users[0] if users else None

def get_user_by_id(user_id):
    return User.objects.get(id=user_id)

def check_time_slot_availability(barber, date, start_time, duration_minutes):
    start_dt = datetime.combine(date, start_time)
    end_dt = start_dt + timedelta(minutes=duration_minutes)
    end_time = end_dt.time()
    
    conflicting_appointments = Appointment.objects.filter(
        barber=barber,
        date=date,
        status='Confirmed'
    ).filter(
        start_time__lt=end_time,
        end_time__gt=start_time
    )
    
    conflicting_exceptions = BarberException.objects.filter(
        barber=barber,
        date=date
    ).filter(
        start_time__lt=end_time,
        end_time__gt=start_time
    )
    
    return not conflicting_appointments.exists() and not conflicting_exceptions.exists()

def get_available_time_slots(barber, appointment_date, service_duration):
    # Working hours: From 12:00 PM to 12:00 AM (Midnight)
    start_dt = datetime.combine(appointment_date, time(12, 0))
    closing_dt = datetime.combine(appointment_date, time(23, 30)) # Last possible start time
    
    slots = []
    current_dt = start_dt
    
    # Fetch confirmed appointments and barber exceptions for the specified date
    appointments = Appointment.objects.filter(barber=barber, date=appointment_date, status='Confirmed')
    exceptions = BarberException.objects.filter(barber=barber, date=appointment_date)
    
    while current_dt <= closing_dt:
        slot_start_time = current_dt.time()
        slot_end_dt = current_dt + timedelta(minutes=service_duration)
        slot_end_time = slot_end_dt.time()
        
        is_available = True
        
        # 1. Check conflict with existing confirmed appointments
        for appt in appointments:
            if not (slot_end_time <= appt.start_time or slot_start_time >= appt.end_time):
                is_available = False
                break
                
        # 2. Check conflict with barber exceptions / breaks
        if is_available:
            for exc in exceptions:
                if not (slot_end_time <= exc.start_time or slot_start_time >= exc.end_time):
                    is_available = False
                    break
        
        if is_available:
            slots.append(slot_start_time.strftime('%H:%M'))
            
        current_dt += timedelta(minutes=30)
        
    return slots