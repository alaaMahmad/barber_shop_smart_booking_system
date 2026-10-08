from django.db import models
import re
import bcrypt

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
            
        if postData.get('password') != postData.get('confirm_pw'):
            errors["pw_match"] = "Password and Confirm Password must match."
            
        return errors

# 1. Custom User Model (Matches Wireframe: First Name & Last Name)
class User(models.Model):
    ROLE_CHOICES = (
        ('customer', 'Customer'),
        ('barber', 'Barber'),
        ('admin', 'Admin'),
    )
    first_name = models.CharField(max_length=45)
    last_name = models.CharField(max_length=45)
    email = models.EmailField(max_length=255, unique=True)
    password = models.CharField(max_length=255)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='customer')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    objects = UserManager()

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.role})"

# 2. Barber Model
class Barber(models.Model):
    user = models.ForeignKey(User, related_name="barber_profile", on_delete=models.CASCADE)
    bio = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.first_name} {self.user.last_name}"

# 3. Service Model (Fixed Services)
class Service(models.Model):
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=6, decimal_places=2)
    duration_minutes = models.IntegerField(default=30)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} - {self.price} Shekels ({self.duration_minutes} mins)"

# 4. Appointment Model
class Appointment(models.Model):
    customer = models.ForeignKey(User, related_name="appointments", on_delete=models.CASCADE)
    barber = models.ForeignKey(Barber, related_name="appointments", on_delete=models.CASCADE)
    service = models.ForeignKey(Service, related_name="appointments", on_delete=models.CASCADE)
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    status = models.CharField(max_length=50, default='Booked') # Booked, Cancelled, Completed
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.customer.first_name} with Barber {self.barber.user.first_name} on {self.date} at {self.start_time}"

# 5. BarberException Model (Days off / unavailabilities)
class BarberException(models.Model):
    barber = models.ForeignKey(Barber, related_name="exceptions", on_delete=models.CASCADE)
    date = models.DateField()
    reason = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Barber {self.barber.user.first_name} off on {self.date}"