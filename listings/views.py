
import random
from datetime import timedelta

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.hashers import make_password, check_password
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.utils import timezone
from django.db import IntegrityError, transaction
from django.contrib.auth.decorators import login_required

from .models import Property, Enquiry, UserProfile, EmailOTP
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
def home(request):
    properties = Property.objects.filter(is_active=True, approval_status='APPROVED')

    locality = request.GET.get('locality', '').strip()
    property_type = request.GET.get('property_type', '')
    max_rent = request.GET.get('max_rent', '').strip()
    gender_preference = request.GET.get('gender_preference', '')

    if locality:
        properties = properties.filter(locality__icontains=locality)

    if property_type in ['PG', 'HOSTEL', 'ROOM', 'FLAT']:
        properties = properties.filter(property_type=property_type)

    if max_rent:
        try:
            max_rent = int(max_rent)
            if max_rent > 0:
                properties = properties.filter(rent__lte=max_rent)
        except ValueError:
            pass

    if gender_preference in ['BOYS', 'GIRLS', 'ANY']:
        properties = properties.filter(
            gender_preference=gender_preference
        )

    return render(
        request,
        'listings/home.html',
        {'properties': properties}
    )

def properties(request):
    properties = Property.objects.filter(is_active=True,approval_status='APPROVED')

    locality = request.GET.get('locality', '').strip()
    property_type = request.GET.get('property_type', '')
    max_rent = request.GET.get('max_rent', '').strip()
    gender_preference = request.GET.get('gender_preference', '')

    if locality:
        properties = properties.filter(locality__icontains=locality)

    if property_type in ['PG', 'HOSTEL', 'ROOM', 'FLAT']:
        properties = properties.filter(property_type=property_type)

    if max_rent:
        try:
            max_rent = int(max_rent)
            if max_rent > 0:
                properties = properties.filter(rent__lte=max_rent)
        except ValueError:
            pass

    if gender_preference in ['BOYS', 'GIRLS', 'ANY']:
        properties = properties.filter(
            gender_preference=gender_preference
        )

    return render(
        request,
        'listings/properties.html',
        {'properties': properties}
    )
@login_required
def tenant_dashboard(request):
    if not hasattr(request.user, 'profile'):
        return redirect('home')

    if request.user.profile.role != 'TENANT':
        return redirect('home')

    enquiries = Enquiry.objects.filter(
        user=request.user
    ).select_related('property').order_by('-created_at')

    return render(
        request,
        'listings/tenant_dashboard.html',
        {'enquiries': enquiries}
    )


@login_required
def owner_dashboard(request):
    if not hasattr(request.user, 'profile'):
        return redirect('home')

    if request.user.profile.role != 'OWNER':
        return redirect('home')

    properties = Property.objects.filter(
        owner=request.user
    ).order_by('-id')

    enquiries = Enquiry.objects.filter(
        property__owner=request.user
    ).select_related(
        'property', 'user'
    ).order_by('-created_at')

    return render(
        request,
        'listings/owner_dashboard.html',
        {
            'properties': properties,
            'enquiries': enquiries,
        }
    )



@login_required
def add_property(request):
    if not hasattr(request.user, 'profile'):
        return redirect('home')

    if request.user.profile.role != 'OWNER':
        return redirect('home')

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        property_type = request.POST.get('property_type', '')
        locality = request.POST.get('locality', '').strip()
        rent = request.POST.get('rent', '')
        gender_preference = request.POST.get('gender_preference', '')
        food_available = request.POST.get('food_available', '')
        available_beds = request.POST.get('available_beds', '')
        description = request.POST.get('description', '').strip()
        image = request.FILES.get('image')

        if not all([
            name, property_type, locality, rent,
            gender_preference, food_available,
            available_beds, description
        ]):
            return render(request, 'listings/add_property.html', {
                'error': 'Please fill in all fields.'
            })

        try:
            rent = int(rent)
            available_beds = int(available_beds)

            if rent <= 0 or available_beds <= 0:
                raise ValueError

        except (ValueError, TypeError):
            return render(request, 'listings/add_property.html', {
                'error': 'Rent and available beds must be positive numbers.'
            })

        if property_type not in ['PG', 'HOSTEL', 'ROOM', 'FLAT']:
            return render(request, 'listings/add_property.html', {
                'error': 'Invalid property type.'
            })

        if gender_preference not in ['BOYS', 'GIRLS', 'ANY']:
            return render(request, 'listings/add_property.html', {
                'error': 'Invalid gender preference.'
            })

        if food_available not in ['yes', 'no']:
            return render(request, 'listings/add_property.html', {
                'error': 'Invalid food availability option.'
            })

        if image:
            allowed_types = ['image/jpeg', 'image/png', 'image/webp']

            if image.content_type not in allowed_types:
                return render(request, 'listings/add_property.html', {
                    'error': 'Only JPG, PNG and WEBP images are allowed.'
                })

            if image.size > 5 * 1024 * 1024:
                return render(request, 'listings/add_property.html', {
                    'error': 'Image size must be less than 5 MB.'
                })

        Property.objects.create(
            owner=request.user,
            name=name,
            property_type=property_type,
            locality=locality,
            rent=rent,
            gender_preference=gender_preference,
            food_available=food_available == 'yes',
            available_beds=available_beds,
            description=description,
            image=image,
            is_active=True,
            approval_status='PENDING',
        )

        messages.success(request, 'Property added successfully!')
        return redirect('owner_dashboard')

    return render(request, 'listings/add_property.html')

def property_detail(request, property_id):
    property = get_object_or_404(
        Property,
        id=property_id,
        is_active=True,
        approval_status='APPROVED'
    )

    return render(request, 'listings/property_detail.html', {
        'property': property
    })

@login_required(login_url='login')
def submit_enquiry(request, property_id):
    property = get_object_or_404(
        Property,
        id=property_id,
        is_active=True,
         approval_status='APPROVED'
    )

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        phone = request.POST.get('phone', '').strip()
        message = request.POST.get('message', '').strip()

        if name and phone and message:
            Enquiry.objects.create(
                property=property,
                user=request.user if request.user.is_authenticated else None,
                name=name,
                phone=phone,
                message=message
            )

            messages.success(
                request,
                'Your enquiry has been submitted successfully!'
            )

            return redirect(
                'property_detail',
                property_id=property.id
            )

        return render(request, 'listings/property_detail.html', {
            'property': property,
            'error': 'Please fill in all fields.'
        })

    return redirect(
        'property_detail',
        property_id=property.id
    )


def register(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '')
        role = request.POST.get('role', '')

        if not username or not email or not password:
            return render(request, 'listings/register.html', {
                'error': 'All fields are required.'
            })

        try:
            validate_email(email)
        except ValidationError:
            return render(request, 'listings/register.html', {
                'error': 'Please enter a valid email address.'
            })

        if User.objects.filter(email__iexact=email).exists():
            return render(request, 'listings/register.html', {
                'error': 'Email already registered.'
            })

        if User.objects.filter(username__iexact=username).exists():
            return render(request, 'listings/register.html', {
                'error': 'Username already exists.'
            })

        if role not in ['TENANT', 'OWNER']:
            return render(request, 'listings/register.html', {
                'error': 'Invalid account role.'
            })

        try:
            with transaction.atomic():
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password,
                    is_active=True
                )

                UserProfile.objects.create(
                    user=user,
                    role=role,
                    is_email_verified=False
                )

        except IntegrityError:
            return render(request, 'listings/register.html', {
                'error': 'Username or email already registered.'
            })

        login(request, user)

        if role == 'OWNER':
            return redirect('owner_dashboard')

        return redirect('tenant_dashboard')

    return render(request, 'listings/register.html')


def send_email_otp(user):
    otp = str(
        random.SystemRandom().randint(100000, 999999)
    )

    EmailOTP.objects.update_or_create(
        user=user,
        defaults={
            'otp_hash': make_password(otp),
            'expires_at': timezone.now() + timedelta(minutes=5),
            'attempts': 0,
        }
    )

    send_mail(
        subject='NayaGhar Email Verification',
        message=(
            f'Your NayaGhar verification OTP is {otp}. '
            'It expires in 5 minutes.'
        ),
        from_email=None,
        recipient_list=[user.email],
        fail_silently=False,
    )


def verify_email(request):
    user_id = request.session.get('pending_verification_user')

    if not user_id:
        return redirect('register')

    user = get_object_or_404(User, id=user_id)

    if user.is_active:
        return redirect('home')

    if request.method == 'POST':
        otp = request.POST.get('otp', '').strip()

        try:
            otp_record = user.email_otp
        except EmailOTP.DoesNotExist:
            return render(request, 'listings/verify_email.html', {
                'error': 'OTP not found. Please register again.'
            })

        if otp_record.expires_at <= timezone.now():
            return render(request, 'listings/verify_email.html', {
                'error': 'OTP expired. Please register again.'
            })

        if otp_record.attempts >= 5:
            return render(request, 'listings/verify_email.html', {
                'error': 'Too many attempts. Please register again.'
            })

        otp_record.attempts += 1
        otp_record.save(update_fields=['attempts'])

        if check_password(otp, otp_record.otp_hash):
            user.profile.is_email_verified = True
            user.profile.save(update_fields=['is_email_verified'])

            user.is_active = True
            user.save(update_fields=['is_active'])

            otp_record.delete()
            del request.session['pending_verification_user']

            login(request, user)
            return redirect('home')

        return render(request, 'listings/verify_email.html', {
            'error': 'Incorrect OTP. Please try again.'
        })

    return render(request, 'listings/verify_email.html')


def user_login(request):
    error = None
    next_url = (
       request.POST.get('next') or request.GET.get('next') or ''
    ).strip()

    if next_url.lower() in ['none', 'null']:
         next_url = ''

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            if user.is_superuser:
                login(request, user)

            elif not hasattr(user, 'profile'):
                error = 'User profile not found.'

            elif user.profile.role in ['OWNER', 'TENANT']:
                login(request, user)

            else:
                error = 'Invalid user role.'

            if user.is_superuser or (
                hasattr(user, 'profile')
                and user.profile.role in ['OWNER', 'TENANT']
            ):
                if next_url and url_has_allowed_host_and_scheme(
                    next_url,
                    allowed_hosts={request.get_host()}
                ):
                    return redirect(next_url)

                if user.is_superuser:
                    return redirect('/admin/')

                if user.profile.role == 'OWNER':
                    return redirect('owner_dashboard')

                return redirect('tenant_dashboard')

        else:
            error = 'Invalid username or password.'

    return render(request, 'listings/login.html', {
        'error': error,
        'next_url': next_url
    })


@require_POST
@login_required
def user_logout(request):
    logout(request)
    return redirect('home')




@login_required
def edit_property(request, property_id):
    if not hasattr(request.user, 'profile'):
        return redirect('home')

    if request.user.profile.role != 'OWNER':
        return redirect('home')

    property = get_object_or_404(
        Property,
        id=property_id,
        owner=request.user
    )

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        property_type = request.POST.get('property_type', '')
        locality = request.POST.get('locality', '').strip()
        rent = request.POST.get('rent', '')
        gender_preference = request.POST.get('gender_preference', '')
        food_available = request.POST.get('food_available', '')
        available_beds = request.POST.get('available_beds', '')
        description = request.POST.get('description', '').strip()
        new_image = request.FILES.get('image')

        if not all([
            name, property_type, locality, rent,
            gender_preference, food_available,
            available_beds, description
        ]):
            return render(request, 'listings/edit_property.html', {
                'property': property,
                'error': 'Please fill in all fields.'
            })

        try:
            rent = int(rent)
            available_beds = int(available_beds)

            if rent <= 0 or available_beds <= 0:
                raise ValueError

        except (ValueError, TypeError):
            return render(request, 'listings/edit_property.html', {
                'property': property,
                'error': 'Rent and available beds must be positive numbers.'
            })

        if property_type not in ['PG', 'HOSTEL', 'ROOM', 'FLAT']:
            return render(request, 'listings/edit_property.html', {
                'property': property,
                'error': 'Invalid property type.'
            })

        if gender_preference not in ['BOYS', 'GIRLS', 'ANY']:
            return render(request, 'listings/edit_property.html', {
                'property': property,
                'error': 'Invalid gender preference.'
            })

        if food_available not in ['yes', 'no']:
            return render(request, 'listings/edit_property.html', {
                'property': property,
                'error': 'Invalid food availability option.'
            })

        if new_image:
            allowed_types = ['image/jpeg', 'image/png', 'image/webp']

            if new_image.content_type not in allowed_types:
                return render(request, 'listings/edit_property.html', {
                    'property': property,
                    'error': 'Only JPG, PNG and WEBP images are allowed.'
                })

            if new_image.size > 5 * 1024 * 1024:
                return render(request, 'listings/edit_property.html', {
                    'property': property,
                    'error': 'Image size must be less than 5 MB.'
                })

        property.name = name
        property.property_type = property_type
        property.locality = locality
        property.rent = rent
        property.gender_preference = gender_preference
        property.food_available = food_available == 'yes'
        property.available_beds = available_beds
        property.description = description
        property.approval_status = 'PENDING'

        if new_image:
            property.image = new_image

        property.save()

        messages.success(
            request,
            'Property updated successfully. It is waiting for admin approval.'
        )
        return redirect('owner_dashboard')

    return render(request, 'listings/edit_property.html', {
        'property': property
    })



@require_POST
@login_required
def delete_property(request, property_id):
    if not hasattr(request.user, 'profile'):
        return redirect('home')

    if request.user.profile.role != 'OWNER':
        return redirect('home')

    property = get_object_or_404(
        Property,
        id=property_id,
        owner=request.user
    )

    property.delete()
    messages.success(request, 'Property deleted successfully!')
    return redirect('owner_dashboard')