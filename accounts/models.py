from datetime import timedelta
from django.utils import timezone
from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models



class CustomUserManager(UserManager):
    def create_superuser(self, phone, password=None, **extra_fields):
        if not phone:
            raise ValueError('The Phone field must be set')
        phone = self.normalize_email(phone)  # Normalize the phone number if needed
        user = self.model(phone=phone, is_staff=True, is_superuser=True, **extra_fields)
        user.set_password(password)
        user.role = 'admin'
        user.is_active = True
        user.username = phone
        user.save(using=self._db)
        return user



class CustomUser(AbstractUser):
    GENDER_CHOICES = [
        ('male', 'Male'),
        ('female', 'Female'),
        ('non_binary', 'Non-binary'),
        ('prefer_not_to_say', 'Prefer not to say'),
    ]

    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('user', 'User'),
    ]

    ETHNICITY_CHOICES = [
        ('asian', 'Asian'),
        ('black_or_african_american', 'Black or African American'),
        ('hispanic_or_latino', 'Hispanic or Latino'),
        ('white', 'White'),
        ('native_american', 'Native American'),
        ('pacific_islander', 'Pacific Islander'),
        ('two_or_more_races', 'Two or more races'),
        ('prefer_not_to_say', 'Prefer not to say'),
    ]

    username = models.CharField(max_length=150, unique=True) 
    name = models.CharField(max_length=100, blank=True, null=True, default="")
    phone = models.CharField(max_length=30, unique=True)
    email = models.EmailField(null=True, blank=True)
    image = models.ImageField(upload_to='users_images/', blank=True, null=True)
    date_of_birth = models.DateField(blank=True, null=True)
    gender = models.CharField(max_length=20, choices=GENDER_CHOICES, blank=True, null=True)
    ethnicity = models.CharField(max_length=50, choices=ETHNICITY_CHOICES, blank=True, null=True)
    biodata = models.TextField(blank=True, null=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='user')
    
    is_verified = models.BooleanField(default=False)
    is_active = models.BooleanField(default=False)
    is_private = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)
    is_staff = models.BooleanField(default=False)  
    is_premium = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    USERNAME_FIELD = "phone" 
    REQUIRED_FIELDS = []

    objects = CustomUserManager()

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        Settings.objects.get_or_create(user=self)

    def __str__(self):
        return f"{self.name} - {self.phone}"



class OTP(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='otp_records')
    otp_code = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)

    def is_valid(self):
        return timezone.now() - self.created_at < timedelta(minutes=5)
    
    
    

class UserInterest(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='interests')
    topic = models.ForeignKey('polls.Topic', on_delete=models.CASCADE, related_name='interested_users')


class Settings(models.Model):
    THEME_CHOICES = [
        ('dark', 'Dark'),
        ('light', 'Light'),
    ]
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='settings')
    notification_on = models.BooleanField(default=True)
    theme = models.CharField(max_length=20, choices=THEME_CHOICES, default='light')


class ActivityLog(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='activity_logs')
    action = models.CharField(max_length=255)
    action_type = models.CharField(max_length=50)  # e.g., 'poll_creation', 'vote_cast', 'subscription_purchase'
    timestamp = models.DateTimeField(auto_now_add=True)


class UserDeleteRequest(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='delete_requests')
    reason = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)