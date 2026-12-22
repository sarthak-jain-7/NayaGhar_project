
import random
from datetime import timedelta

from PIL import Image, UnidentifiedImageError

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .models import EmailOTP, Enquiry, Property, UserProfile


MAX_IMAGE_SIZE = 5 * 1024 * 1024
ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}
PROPERTY_TYPES = {"PG", "HOSTEL", "ROOM", "FLAT"}
GENDER_PREFERENCES = {"BOYS", "GIRLS", "ANY"}
USER_ROLES = {"TENANT", "OWNER"}


def validate_property_image(image):
    if image.size > MAX_IMAGE_SIZE:
        return "Image size must be less than 5 MB."

    try:
        image.seek(0)
        image_file = Image.open(image)

        if image_file.format not in ALLOWED_IMAGE_FORMATS:
            image.seek(0)
            return "Only JPG, PNG and WEBP images are allowed."

        image_file.verify()
        image.seek(0)

    except (UnidentifiedImageError, OSError, ValueError, SyntaxError):
        image.seek(0)
        return "Please upload a valid image file."

    return None


def send_email_otp(user):
    otp = str(random.SystemRandom().randint(100000, 999999))

    EmailOTP.objects.update_or_create(
        user=user,
        defaults={
            "otp_hash": make_password(otp),
            "expires_at": timezone.now() + timedelta(minutes=5),
            "attempts": 0,
        },
    )

    send_mail(
        subject="NayaGhar Email Verification",
        message=(
            f"Your NayaGhar verification OTP is {otp}. "
            "It expires in 5 minutes."
        ),
        from_email=None,
        recipient_list=[user.email],
        fail_silently=False,
    )


def home(request):
    property_list = Property.objects.filter(
        is_active=True,
        approval_status="APPROVED",
    )

    locality = request.GET.get("locality", "").strip()
    property_type = request.GET.get("property_type", "")
    max_rent = request.GET.get("max_rent", "").strip()
    gender_preference = request.GET.get("gender_preference", "")

    if locality:
        property_list = property_list.filter(locality__icontains=locality)

    if property_type in PROPERTY_TYPES:
        property_list = property_list.filter(property_type=property_type)

    if max_rent:
        try:
            max_rent_value = int(max_rent)
            if max_rent_value > 0:
                property_list = property_list.filter(rent__lte=max_rent_value)
        except ValueError:
            pass

    if gender_preference in GENDER_PREFERENCES:
        property_list = property_list.filter(
            gender_preference=gender_preference
        )

    return render(
        request,
        "listings/home.html",
        {"properties": property_list},
    )


def properties(request):
    property_list = Property.objects.filter(
        is_active=True,
        approval_status="APPROVED",
    )

    locality = request.GET.get("locality", "").strip()
    property_type = request.GET.get("property_type", "")
    max_rent = request.GET.get("max_rent", "").strip()
    gender_preference = request.GET.get("gender_preference", "")

    if locality:
        property_list = property_list.filter(locality__icontains=locality)

    if property_type in PROPERTY_TYPES:
        property_list = property_list.filter(property_type=property_type)

    if max_rent:
        try:
            max_rent_value = int(max_rent)
            if max_rent_value > 0:
                property_list = property_list.filter(rent__lte=max_rent_value)
        except ValueError:
            pass

    if gender_preference in GENDER_PREFERENCES:
        property_list = property_list.filter(
            gender_preference=gender_preference
        )

    return render(
        request,
        "listings/properties.html",
        {"properties": property_list},
    )

def register(request):
    if request.method != "POST":
        return render(request, "listings/register.html")

    username = request.POST.get("username", "").strip()
    email = request.POST.get("email", "").strip().lower()
    password = request.POST.get("password", "")
    role = request.POST.get("role", "")

    if not username or not email or not password:
        return render(
            request,
            "listings/register.html",
            {"error": "All fields are required."},
        )

    try:
        validate_email(email)
    except ValidationError:
        return render(
            request,
            "listings/register.html",
            {"error": "Please enter a valid email address."},
        )

    if role not in USER_ROLES:
        return render(
            request,
            "listings/register.html",
            {"error": "Invalid account role."},
        )

    existing_user = User.objects.filter(email__iexact=email).first()

    if existing_user:
        if existing_user.is_active:
            return render(
                request,
                "listings/register.html",
                {"error": "Email already registered. Please login."},
            )

        if (
            existing_user.username.lower() != username.lower()
            or not existing_user.check_password(password)
        ):
            return render(
                request,
                "listings/register.html",
                {"error": "Username or password is incorrect."},
            )

        if not hasattr(existing_user, "profile"):
            return render(
                request,
                "listings/register.html",
                {"error": "Account verification could not be resumed."},
            )

        if existing_user.profile.is_email_verified:
            return render(
                request,
                "listings/register.html",
                {"error": "Please login to your account."},
            )

        user = existing_user
        existing_otp = EmailOTP.objects.filter(user=user).first()

        if existing_otp:
            elapsed = timezone.now() - existing_otp.created_at
            if elapsed < timedelta(seconds=60):
                request.session["pending_verification_user"] = user.id
                request.session.pop("registration_recovery", None)
                return redirect("verify_email")

    else:
        if User.objects.filter(username__iexact=username).exists():
            return render(
                request,
                "listings/register.html",
                {"error": "Username already exists."},
            )

        validation_user = User(username=username, email=email)

        try:
            validate_password(password, user=validation_user)
        except ValidationError as error:
            return render(
                request,
                "listings/register.html",
                {"error": " ".join(error.messages)},
            )

        try:
            with transaction.atomic():
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password,
                    is_active=False,
                )
                UserProfile.objects.create(
                    user=user,
                    role=role,
                    is_email_verified=False,
                )
        except IntegrityError:
            return render(
                request,
                "listings/register.html",
                {"error": "Username or email already registered."},
            )

    try:
        send_email_otp(user)
    except Exception:
        EmailOTP.objects.filter(user=user).delete()

        if not existing_user:
            user.delete()

        return render(
            request,
            "listings/register.html",
            {"error": "Unable to send verification email. Please try again."},
        )

    request.session["pending_verification_user"] = user.id
    request.session.pop("registration_recovery", None)
    return redirect("verify_email")


def user_login(request):
    error = None
    next_url = (
        request.POST.get("next") or request.GET.get("next") or ""
    ).strip()

    if next_url.lower() in {"none", "null"}:
        next_url = ""

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        user = authenticate(
            request,
            username=username,
            password=password,
        )

        if user is None:
            error = "Invalid username or password."
        elif user.is_superuser:
            login(request, user)
        elif not hasattr(user, "profile"):
            error = "User profile not found."
        elif user.profile.role not in USER_ROLES:
            error = "Invalid user role."
        else:
            login(request, user)

        if user is not None and (
            user.is_superuser
            or (
                hasattr(user, "profile")
                and user.profile.role in USER_ROLES
            )
        ):
            if next_url and url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
            ):
                return redirect(next_url)

            if user.is_superuser:
                return redirect("/admin/")

            if user.profile.role == "OWNER":
                return redirect("owner_dashboard")

            return redirect("tenant_dashboard")

    return render(
        request,
        "listings/login.html",
        {"error": error, "next_url": next_url},
    )


@login_required
def tenant_dashboard(request):
    if not hasattr(request.user, "profile"):
        return redirect("home")

    if request.user.profile.role != "TENANT":
        return redirect("home")

    enquiries = (
        Enquiry.objects.filter(user=request.user)
        .select_related("property")
        .order_by("-created_at")
    )

    return render(
        request,
        "listings/tenant_dashboard.html",
        {"enquiries": enquiries},
    )


@login_required
def owner_dashboard(request):
    if not hasattr(request.user, "profile"):
        return redirect("home")

    if request.user.profile.role != "OWNER":
        return redirect("home")

    property_list = Property.objects.filter(
        owner=request.user
    ).order_by("-id")

    enquiries = (
        Enquiry.objects.filter(property__owner=request.user)
        .select_related("property", "user")
        .order_by("-created_at")
    )

    return render(
        request,
        "listings/owner_dashboard.html",
        {
            "properties": property_list,
            "enquiries": enquiries,
        },
    )


@login_required
def add_property(request):
    if not hasattr(request.user, "profile"):
        return redirect("home")

    if request.user.profile.role != "OWNER":
        return redirect("home")

    if request.method != "POST":
        return render(request, "listings/add_property.html")

    name = request.POST.get("name", "").strip()
    property_type = request.POST.get("property_type", "")
    locality = request.POST.get("locality", "").strip()
    rent = request.POST.get("rent", "")
    gender_preference = request.POST.get("gender_preference", "")
    food_available = request.POST.get("food_available", "")
    available_beds = request.POST.get("available_beds", "")
    description = request.POST.get("description", "").strip()
    image = request.FILES.get("image")

    if not all(
        [
            name,
            property_type,
            locality,
            rent,
            gender_preference,
            food_available,
            available_beds,
            description,
        ]
    ):
        return render(
            request,
            "listings/add_property.html",
            {"error": "Please fill in all fields."},
        )

    try:
        rent = int(rent)
        available_beds = int(available_beds)
        if rent <= 0 or available_beds <= 0:
            raise ValueError
    except (ValueError, TypeError):
        return render(
            request,
            "listings/add_property.html",
            {"error": "Rent and available beds must be positive numbers."},
        )

    if property_type not in PROPERTY_TYPES:
        return render(
            request,
            "listings/add_property.html",
            {"error": "Invalid property type."},
        )

    if gender_preference not in GENDER_PREFERENCES:
        return render(
            request,
            "listings/add_property.html",
            {"error": "Invalid gender preference."},
        )

    if food_available not in {"yes", "no"}:
        return render(
            request,
            "listings/add_property.html",
            {"error": "Invalid food availability option."},
        )

    if image:
        image_error = validate_property_image(image)
        if image_error:
            return render(
                request,
                "listings/add_property.html",
                {"error": image_error},
            )

    Property.objects.create(
        owner=request.user,
        name=name,
        property_type=property_type,
        locality=locality,
        rent=rent,
        gender_preference=gender_preference,
        food_available=food_available == "yes",
        available_beds=available_beds,
        description=description,
        image=image,
        is_active=True,
        approval_status="PENDING",
    )

    messages.success(request, "Property added successfully!")
    return redirect("owner_dashboard")


def property_detail(request, property_id):
    property_obj = get_object_or_404(
        Property,
        id=property_id,
        is_active=True,
        approval_status="APPROVED",
    )

    return render(
        request,
        "listings/property_detail.html",
        {"property": property_obj},
    )

@require_POST
@login_required(login_url="login")
def submit_enquiry(request, property_id):
    property_obj = get_object_or_404(
        Property,
        id=property_id,
        is_active=True,
        approval_status="APPROVED",
    )

    name = request.POST.get("name", "").strip()
    phone = request.POST.get("phone", "").strip()
    message = request.POST.get("message", "").strip()

    if not name or not phone or not message:
        return render(
            request,
            "listings/property_detail.html",
            {
                "property": property_obj,
                "error": "Please fill in all fields.",
            },
        )

    Enquiry.objects.create(
        property=property_obj,
        user=request.user,
        name=name,
        phone=phone,
        message=message,
    )

    messages.success(
        request,
        "Your enquiry has been submitted successfully!",
    )

    return redirect(
        "property_detail",
        property_id=property_obj.id,
    )


@require_POST
def recover_pending_registration(request):
    email = request.POST.get("email", "").strip().lower()

    user = User.objects.filter(
        email__iexact=email,
        is_active=False,
    ).first()

    if (
        user
        and hasattr(user, "profile")
        and not user.profile.is_email_verified
    ):
        existing_otp = EmailOTP.objects.filter(user=user).first()

        request.session["pending_verification_user"] = user.id
        request.session["registration_recovery"] = True

        if (
            existing_otp
            and existing_otp.expires_at > timezone.now()
            and timezone.now() - existing_otp.created_at
            < timedelta(seconds=60)
        ):
            messages.info(
                request,
                "If an unfinished registration exists, check your email for the code.",
            )
            return redirect("verify_email")

        try:
            send_email_otp(user)
        except Exception:
            EmailOTP.objects.filter(user=user).delete()
            request.session.pop("pending_verification_user", None)
            request.session.pop("registration_recovery", None)

    messages.info(
        request,
        "If an unfinished registration exists for that email, a verification code has been sent.",
    )
    return redirect("register")


def verify_email(request):
    user_id = request.session.get("pending_verification_user")

    if not user_id:
        return redirect("register")

    user = get_object_or_404(User, id=user_id)

    if user.is_active:
        request.session.pop("pending_verification_user", None)
        request.session.pop("registration_recovery", None)
        return redirect("home")

    if request.method == "POST":
        otp = request.POST.get("otp", "").strip()

        if len(otp) != 6 or not otp.isdigit():
            return render(
                request,
                "listings/verify_email.html",
                {"error": "Enter the 6-digit verification code."},
            )

        try:
            otp_record = user.email_otp
        except EmailOTP.DoesNotExist:
            return render(
                request,
                "listings/verify_email.html",
                {"error": "OTP not found. Please request a new OTP."},
            )

        if otp_record.expires_at <= timezone.now():
            otp_record.delete()
            return render(
                request,
                "listings/verify_email.html",
                {"error": "OTP expired. Please request a new OTP."},
            )

        if otp_record.attempts >= 5:
            otp_record.delete()
            return render(
                request,
                "listings/verify_email.html",
                {"error": "Too many attempts. Please request a new OTP."},
            )

        otp_record.attempts += 1
        otp_record.save(update_fields=["attempts"])

        if not check_password(otp, otp_record.otp_hash):
            if otp_record.attempts >= 5:
                otp_record.delete()
                error_message = "Too many attempts. Please request a new OTP."
            else:
                error_message = "Incorrect OTP. Please try again."

            return render(
                request,
                "listings/verify_email.html",
                {"error": error_message},
            )

        otp_record.delete()

        if request.session.get("registration_recovery"):
            request.session["pending_password_setup_user"] = user.id
            request.session.pop("pending_verification_user", None)
            return redirect("set_recovery_password")

        if not hasattr(user, "profile"):
            return redirect("register")

        user.profile.is_email_verified = True
        user.profile.save(update_fields=["is_email_verified"])

        user.is_active = True
        user.save(update_fields=["is_active"])

        request.session.pop("pending_verification_user", None)
        request.session.pop("registration_recovery", None)

        login(request, user)
        return redirect("home")

    return render(request, "listings/verify_email.html")


def set_recovery_password(request):
    user_id = request.session.get("pending_password_setup_user")

    if not user_id:
        return redirect("register")

    user = get_object_or_404(
        User,
        id=user_id,
        is_active=False,
    )

    if request.method == "POST":
        password = request.POST.get("password", "")
        confirm_password = request.POST.get("confirm_password", "")

        if password != confirm_password:
            return render(
                request,
                "listings/set_recovery_password.html",
                {"error": "Passwords do not match."},
            )

        try:
            validate_password(password, user)
        except ValidationError as error:
            return render(
                request,
                "listings/set_recovery_password.html",
                {"error": " ".join(error.messages)},
            )

        user.set_password(password)
        user.is_active = True
        user.save(update_fields=["password", "is_active"])

        user.profile.is_email_verified = True
        user.profile.save(update_fields=["is_email_verified"])

        request.session.pop("pending_password_setup_user", None)
        request.session.pop("registration_recovery", None)
        request.session.pop("pending_verification_user", None)

        login(
            request,
            user,
            backend="django.contrib.auth.backends.ModelBackend",
        )
        messages.success(
            request,
            "Your password has been reset successfully.",
        )
        return redirect("home")

    return render(request, "listings/set_recovery_password.html")


@require_POST
def resend_email_otp(request):
    user_id = request.session.get("pending_verification_user")

    if not user_id:
        return redirect("register")

    user = get_object_or_404(User, id=user_id)

    if user.is_active:
        request.session.pop("pending_verification_user", None)
        request.session.pop("registration_recovery", None)
        return redirect("home")

    existing_otp = EmailOTP.objects.filter(user=user).first()

    if existing_otp:
        elapsed = timezone.now() - existing_otp.created_at

        if elapsed < timedelta(seconds=60):
            messages.error(
                request,
                "Please wait 60 seconds before requesting another OTP.",
            )
            return redirect("verify_email")

    try:
        send_email_otp(user)
    except Exception:
        EmailOTP.objects.filter(user=user).delete()
        messages.error(
            request,
            "Unable to send OTP. Please try again later.",
        )
        return redirect("verify_email")

    messages.success(request, "A new OTP has been sent to your email.")
    return redirect("verify_email")


@require_POST
@login_required
def user_logout(request):
    logout(request)
    return redirect("home")


@login_required
def edit_property(request, property_id):
    if not hasattr(request.user, "profile"):
        return redirect("home")

    if request.user.profile.role != "OWNER":
        return redirect("home")

    property_obj = get_object_or_404(
        Property,
        id=property_id,
        owner=request.user,
    )

    if request.method != "POST":
        return render(
            request,
            "listings/edit_property.html",
            {"property": property_obj},
        )

    name = request.POST.get("name", "").strip()
    property_type = request.POST.get("property_type", "")
    locality = request.POST.get("locality", "").strip()
    rent = request.POST.get("rent", "")
    gender_preference = request.POST.get("gender_preference", "")
    food_available = request.POST.get("food_available", "")
    available_beds = request.POST.get("available_beds", "")
    description = request.POST.get("description", "").strip()
    new_image = request.FILES.get("image")

    if not all(
        [
            name,
            property_type,
            locality,
            rent,
            gender_preference,
            food_available,
            available_beds,
            description,
        ]
    ):
        return render(
            request,
            "listings/edit_property.html",
            {
                "property": property_obj,
                "error": "Please fill in all fields.",
            },
        )

    try:
        rent = int(rent)
        available_beds = int(available_beds)
        if rent <= 0 or available_beds <= 0:
            raise ValueError
    except (ValueError, TypeError):
        return render(
            request,
            "listings/edit_property.html",
            {
                "property": property_obj,
                "error": "Rent and available beds must be positive numbers.",
            },
        )

    if property_type not in PROPERTY_TYPES:
        return render(
            request,
            "listings/edit_property.html",
            {
                "property": property_obj,
                "error": "Invalid property type.",
            },
        )

    if gender_preference not in GENDER_PREFERENCES:
        return render(
            request,
            "listings/edit_property.html",
            {
                "property": property_obj,
                "error": "Invalid gender preference.",
            },
        )

    if food_available not in {"yes", "no"}:
        return render(
            request,
            "listings/edit_property.html",
            {
                "property": property_obj,
                "error": "Invalid food availability option.",
            },
        )

    if new_image:
        image_error = validate_property_image(new_image)
        if image_error:
            return render(
                request,
                "listings/edit_property.html",
                {
                    "property": property_obj,
                    "error": image_error,
                },
            )

    property_obj.name = name
    property_obj.property_type = property_type
    property_obj.locality = locality
    property_obj.rent = rent
    property_obj.gender_preference = gender_preference
    property_obj.food_available = food_available == "yes"
    property_obj.available_beds = available_beds
    property_obj.description = description
    property_obj.approval_status = "PENDING"

    if new_image:
        property_obj.image = new_image

    property_obj.save()

    messages.success(
        request,
        "Property updated successfully. It is waiting for admin approval.",
    )
    return redirect("owner_dashboard")


@require_POST
@login_required
def delete_property(request, property_id):
    if not hasattr(request.user, "profile"):
        return redirect("home")

    if request.user.profile.role != "OWNER":
        return redirect("home")

    property_obj = get_object_or_404(
        Property,
        id=property_id,
        owner=request.user,
    )

    property_obj.delete()
    messages.success(request, "Property deleted successfully!")
    return redirect("owner_dashboard")
