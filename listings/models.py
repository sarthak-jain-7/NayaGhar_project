from django.db import models
from django.contrib.auth.models import User
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.contrib.auth.models import User
class Property(models.Model):
    PROPERTY_TYPES = [
        ('PG', 'PG'),
        ('HOSTEL', 'Hostel'),
        ('ROOM', 'Room'),
        ('FLAT', 'Flat'),
    ]
    GENDER_CHOICES = [
    ('BOYS', 'Boys'),
    ('GIRLS', 'Girls'),
    ('ANY', 'Any'),
   ]
    image = models.ImageField(
      upload_to='property_images/',
      blank=True,
      null=True
    )
    name = models.CharField(max_length=150)
    property_type = models.CharField(max_length=10, choices=PROPERTY_TYPES)
    locality = models.CharField(max_length=100)
    rent = models.PositiveIntegerField()
    gender_preference = models.CharField(max_length=20, choices=GENDER_CHOICES)
    food_available = models.BooleanField(default=False)
    available_beds = models.PositiveIntegerField(default=0)
    description = models.TextField()
    is_active = models.BooleanField(default=True)
    approval_status = models.CharField(
       max_length=10,
       choices=[
            ('PENDING', 'Pending'),
            ('APPROVED', 'Approved'),
            ('REJECTED', 'Rejected'),
        ],
        default='PENDING'
    )
    owner = models.ForeignKey(
    User,
    on_delete=models.CASCADE,
    null=True,
    blank=True,
    related_name='properties'
)

    def __str__(self):
        return self.name

    

class Enquiry(models.Model):
    property = models.ForeignKey(
        Property,
        on_delete=models.CASCADE,
        related_name='enquiries'
    )
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='enquiries'
    )
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15)
    message = models.TextField()

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} - {self.property.name}"

class UserProfile(models.Model):
    is_email_verified = models.BooleanField(default=False)

    ROLE_CHOICES = [
        ('TENANT', 'Tenant'),
        ('OWNER', 'Property Owner'),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile'
    )

    role = models.CharField(
        max_length=10,
        choices=ROLE_CHOICES
    )

    def __str__(self):
        return f"{self.user.username} - {self.role}"

class EmailOTP(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='email_otp'
    )
    otp_hash = models.CharField(max_length=128)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    attempts = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"OTP for {self.user.username}"