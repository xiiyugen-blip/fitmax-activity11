from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib import messages
from django.core.signing import TimestampSigner, BadSignature, SignatureExpired
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from .forms import LoginForm, RegisterForm
from .models import PasswordResetOTP
from .utils import create_otp_for_user
from users.models import UserProfile
from users.firebase_sync import sync_user_to_firestore

LOGIN_OTP_COOKIE_DAYS = 30
LOGIN_OTP_SIGNER = TimestampSigner(salt='fitmax-login-otp')


def _get_trusted_device_cookie_name(user):
    return f'fitmax_trusted_device_{user.pk}'


def _is_device_trusted(request, user):
    cookie_value = request.COOKIES.get(_get_trusted_device_cookie_name(user))
    if not cookie_value:
        return False
    try:
        signed_user_id = LOGIN_OTP_SIGNER.unsign(cookie_value, max_age=60 * 60 * 24 * LOGIN_OTP_COOKIE_DAYS)
    except (BadSignature, SignatureExpired):
        return False
    return signed_user_id == str(user.pk)


def _remember_device(response, user):
    response.set_signed_cookie(
        _get_trusted_device_cookie_name(user),
        LOGIN_OTP_SIGNER.sign(str(user.pk)),
        salt='fitmax-login-otp',
        max_age=60 * 60 * 24 * LOGIN_OTP_COOKIE_DAYS,
        httponly=True,
        samesite='Lax',
    )


def _clear_trusted_device(response, user):
    response.delete_cookie(_get_trusted_device_cookie_name(user), path='/', samesite='Lax')


def _send_login_otp(user):
    otp_record, email_sent = create_otp_for_user(user, recipient_email=user.email)
    return otp_record, email_sent


def login_view(request):
    form = LoginForm(request.POST or None)

    if request.method == 'POST':
        if form.is_valid():  # ✅ includes CAPTCHA validation
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']

            user = authenticate(request, username=username, password=password)

            if user is not None:
                user_profile, _ = UserProfile.objects.get_or_create(user=user)
                if user_profile.require_login_otp and not _is_device_trusted(request, user):
                    otp_record, email_sent = _send_login_otp(user)
                    if otp_record and email_sent:
                        request.session['login_otp_user_id'] = user.id
                        request.session['login_otp_pending'] = True
                        request.session['login_otp_record_id'] = otp_record.id
                        messages.success(request, 'A verification code was sent to your email. Enter it to continue.')
                        return redirect('security:verify_login_otp')

                    if not user.email:
                        messages.error(request, 'Unable to send OTP because this account has no email address configured. Please update your email in account settings.')
                    else:
                        messages.error(request, f'Unable to send the verification code to {user.email}. Please check your email address or try again later.')
                    return render(request, 'login.html', {'form': form})

                sync_user_to_firestore(user, user_profile=user_profile, request=request)
                login(request, user)
                if not user_profile.is_completed:
                    return redirect('users:onboarding')

                try:
                    profile = user.profile
                except Exception:
                    from users.models import Profile
                    profile, _ = Profile.objects.get_or_create(user=user)

                if not profile.goal:
                    return redirect('users:setup')

                return redirect('users:dashboard')
            else:
                messages.error(request, 'Invalid username or password.')
        else:
            messages.error(request, 'Invalid CAPTCHA. Please try again.')

    return render(request, 'login.html', {'form': form})


def register_view(request):
    form = RegisterForm(request.POST or None, request.FILES or None)

    if request.method == 'POST':
        if form.is_valid():
            user = get_user_model().objects.create_user(
                username=form.cleaned_data['username'],
                email=form.cleaned_data['email'],
                password=form.cleaned_data['password1'],
                first_name=form.cleaned_data.get('first_name', ''),
                last_name=form.cleaned_data.get('last_name', ''),
            )

            profile, _ = UserProfile.objects.get_or_create(user=user)
            profile.age = form.cleaned_data.get('age')
            profile.gender = form.cleaned_data.get('gender')
            profile.height_cm = form.cleaned_data.get('height_cm')
            profile.weight_kg = form.cleaned_data.get('weight_kg')
            profile.fitness_goal = form.cleaned_data.get('fitness_goal')
            profile.fitness_level = form.cleaned_data.get('fitness_level')

            profile_picture = form.cleaned_data.get('profile_picture')
            if profile_picture:
                from users.utils import optimize_profile_image_upload
                optimized_file = optimize_profile_image_upload(profile_picture)
                profile.profile_picture.save(profile_picture.name, optimized_file, save=False)

            profile.save()

            sync_user_to_firestore(user, user_profile=profile, request=request, password=form.cleaned_data['password1'])

            login(request, user)
            messages.success(request, 'Account created successfully.')
            return redirect('users:onboarding')

    return render(request, 'register.html', {'form': form})


def logout_view(request):
    logout(request)
    response = redirect('security:login')
    if getattr(request.user, 'pk', None):
        _clear_trusted_device(response, request.user)
    return response


def verify_login_otp_view(request):
    user_id = request.session.get('login_otp_user_id')
    pending = request.session.get('login_otp_pending')
    otp_id = request.session.get('login_otp_record_id')

    if not user_id or not pending or not otp_id:
        messages.error(request, 'Your login verification session has expired. Please sign in again.')
        return redirect('security:login')

    user = get_user_model().objects.filter(id=user_id).first()
    if not user:
        messages.error(request, 'User not found. Please sign in again.')
        return redirect('security:login')

    otp_record = PasswordResetOTP.objects.filter(id=otp_id, user=user).first()
    if not otp_record:
        messages.error(request, 'The verification code is no longer available. Please sign in again.')
        return redirect('security:login')

    if otp_record.is_expired():
        messages.error(request, 'The verification code has expired. Please sign in again.')
        return redirect('security:login')

    if request.method == 'POST':
        otp_input = ''.join(request.POST.getlist('otp'))
        if otp_record.verify_otp(otp_input):
            otp_record.is_verified = True
            otp_record.save(update_fields=['is_verified'])
            request.session.pop('login_otp_user_id', None)
            request.session.pop('login_otp_pending', None)
            request.session.pop('login_otp_record_id', None)
            login(request, user)
            user_profile, _ = UserProfile.objects.get_or_create(user=user)
            response = redirect('users:onboarding' if not user_profile.is_completed else 'users:dashboard')
            if user_profile.is_completed:
                try:
                    profile = user.profile
                except Exception:
                    from users.models import Profile
                    profile, _ = Profile.objects.get_or_create(user=user)
                if not profile.goal:
                    response = redirect('users:setup')
                else:
                    response = redirect('users:dashboard')
            else:
                response = redirect('users:onboarding')

            remember_device = bool(request.POST.get('remember_device'))
            if remember_device:
                _remember_device(response, user)
            else:
                _clear_trusted_device(response, user)
            return response

        otp_record.increment_attempts()
        messages.error(request, 'The verification code is incorrect. Please try again.')

    time_remaining = (otp_record.expires_at - timezone.now()).total_seconds()
    minutes = int(time_remaining // 60)
    seconds = int(time_remaining % 60)
    return render(request, 'verify_otp.html', {
        'user': user,
        'minutes': minutes,
        'seconds': seconds,
        'can_resend': False,
        'show_remember_device': True,
    })


@csrf_exempt
def forgot_password_view(request):
    """Step 1: User verifies username and password before receiving OTP."""
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        email = request.POST.get('email', '').strip()
        User = get_user_model()

        if not username or not password or not email:
            messages.error(request, 'Please enter your username, password, and email address.')
            return render(request, 'forgot_password.html')

        user = authenticate(request, username=username, password=password)
        if user is None:
            messages.error(request, 'The username or password is incorrect. Please try again.')
            return render(request, 'forgot_password.html')

        otp_record, email_sent = create_otp_for_user(user, recipient_email=email)

        if email_sent:
            messages.success(request, 'A verification code has been sent to your email.')
            request.session['password_reset_user_id'] = user.id
            return redirect('security:verify_otp')

        messages.error(request, 'Failed to send email. Please try again.')
        return render(request, 'forgot_password.html')

    return render(request, 'forgot_password.html')


def verify_otp_view(request):
    """Step 2: User enters OTP to verify"""
    User = get_user_model()
    user_id = request.session.get('password_reset_user_id')
    
    if not user_id:
        messages.error(request, 'Invalid session. Please start again.')
        return redirect('security:forgot_password')
    
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        messages.error(request, 'User not found.')
        return redirect('security:forgot_password')
    
    # Get the latest OTP record
    try:
        otp_record = PasswordResetOTP.objects.filter(user=user).latest('created_at')
    except PasswordResetOTP.DoesNotExist:
        messages.error(request, 'No OTP found. Please request a new one.')
        return redirect('security:forgot_password')
    
    # Check if OTP has expired or max attempts exceeded
    if otp_record.is_expired():
        messages.error(request, 'OTP has expired. Please request a new one.')
        return redirect('security:forgot_password')
    
    if otp_record.is_max_attempts_exceeded():
        messages.error(request, 'Maximum attempts exceeded. Please request a new OTP.')
        return redirect('security:forgot_password')
    
    if request.method == 'POST':
        otp_input = ''.join(request.POST.getlist('otp'))  # Get OTP from individual digits
        
        if not otp_input or len(otp_input) != 6:
            messages.error(request, 'Please enter a valid 6-digit code.')
            otp_record.increment_attempts()
        elif otp_record.verify_otp(otp_input):
            # OTP is correct
            otp_record.is_verified = True
            otp_record.save()
            request.session['otp_verified'] = True
            messages.success(request, 'Code verified successfully!')
            return redirect('security:create_new_password')
        else:
            # OTP is incorrect
            otp_record.increment_attempts()
            remaining_attempts = otp_record.max_attempts - otp_record.attempt_count
            if remaining_attempts > 0:
                messages.error(request, f'Incorrect code. {remaining_attempts} attempt(s) remaining.')
            else:
                messages.error(request, 'Maximum attempts exceeded. Please request a new OTP.')
    
    # Calculate time remaining for OTP expiration
    time_remaining = (otp_record.expires_at - timezone.now()).total_seconds()
    minutes = int(time_remaining // 60)
    seconds = int(time_remaining % 60)
    
    context = {
        'user': user,
        'minutes': minutes,
        'seconds': seconds,
        'can_resend': time_remaining < 0,
    }
    
    return render(request, 'verify_otp.html', context)


@csrf_exempt
def resend_otp_view(request):
    """Resend OTP to the email address from the reset request."""
    User = get_user_model()
    user_id = request.session.get('password_reset_user_id')

    if not user_id:
        messages.error(request, 'Invalid session. Please start again.')
        return redirect('security:forgot_password')

    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        messages.error(request, 'User not found.')
        return redirect('security:forgot_password')

    recipient_email = request.POST.get('email', '').strip() or user.email
    otp_record, email_sent = create_otp_for_user(user, recipient_email=recipient_email)

    if email_sent:
        messages.success(request, 'A new verification code has been sent to your email.')
    else:
        messages.error(request, f'Failed to send the verification code to {recipient_email}. Please try again.')

    return redirect('security:verify_otp')


def create_new_password_view(request):
    """Step 3: User creates new password"""
    User = get_user_model()
    user_id = request.session.get('password_reset_user_id')
    otp_verified = request.session.get('otp_verified')
    
    if not user_id or not otp_verified:
        messages.error(request, 'Invalid session. Please start again.')
        return redirect('security:forgot_password')
    
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        messages.error(request, 'User not found.')
        return redirect('security:forgot_password')
    
    if request.method == 'POST':
        password1 = request.POST.get('password1', '')
        password2 = request.POST.get('password2', '')
        
        # Validation
        if not password1 or not password2:
            messages.error(request, 'Both password fields are required.')
        elif password1 != password2:
            messages.error(request, 'Passwords do not match.')
        elif len(password1) < 8:
            messages.error(request, 'Password must be at least 8 characters long.')
        elif password1.isdigit():
            messages.error(request, 'Password cannot be entirely numeric.')
        else:
            # Update password
            user.set_password(password1)
            user.save()
            
            # Mark OTP as used
            otp_record = PasswordResetOTP.objects.filter(user=user).latest('created_at')
            otp_record.is_verified = True
            otp_record.save()
            
            # Clear session
            if 'password_reset_user_id' in request.session:
                del request.session['password_reset_user_id']
            if 'otp_verified' in request.session:
                del request.session['otp_verified']
            
            messages.success(request, 'Your password has been changed successfully!')
            return redirect('security:password_reset_success')
    
    return render(request, 'create_new_password.html')


def password_reset_success_view(request):
    """Success page after password reset"""
    return render(request, 'password_reset_success.html')