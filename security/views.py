from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib import messages
from django.utils import timezone
from .forms import LoginForm, RegisterForm
from .models import PasswordResetOTP
from .utils import create_otp_for_user
from users.models import UserProfile


def login_view(request):
    form = LoginForm(request.POST or None)

    if request.method == 'POST':
        if form.is_valid():  # ✅ includes CAPTCHA validation
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']

            user = authenticate(request, username=username, password=password)

            if user is not None:
                login(request, user)
                from users.models import UserProfile

                user_profile, _ = UserProfile.objects.get_or_create(user=user)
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
    form = RegisterForm(request.POST or None)

    if request.method == 'POST':
        if form.is_valid():
            user = get_user_model().objects.create_user(
                username=form.cleaned_data['username'],
                email=form.cleaned_data['email'],
                password=form.cleaned_data['password1'],
            )

            profile, _ = UserProfile.objects.get_or_create(user=user)
            profile.age = form.cleaned_data['age']
            profile.gender = form.cleaned_data['gender']
            profile.height_cm = form.cleaned_data['height_cm']
            profile.weight_kg = form.cleaned_data['weight_kg']
            profile.fitness_goal = form.cleaned_data['fitness_goal']
            profile.fitness_level = form.cleaned_data['fitness_level']
            profile.is_completed = True
            profile.save()

            login(request, user)
            messages.success(request, 'Account created successfully.')
            return redirect('users:dashboard')

    return render(request, 'register.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('security:login')


def forgot_password_view(request):
    """Step 1: User enters email to receive OTP"""
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        User = get_user_model()
        
        if not email:
            messages.error(request, 'Please enter your email address.')
            return render(request, 'forgot_password.html')
        
        try:
            user = User.objects.get(email=email)
            # Create OTP and send email
            otp_record, email_sent = create_otp_for_user(user)
            
            if email_sent:
                messages.success(request, 'A verification code has been sent to your email.')
                # Store user ID in session for OTP verification
                request.session['password_reset_user_id'] = user.id
                return redirect('security:verify_otp')
            else:
                messages.error(request, 'Failed to send email. Please try again.')
                return render(request, 'forgot_password.html')
                
        except User.DoesNotExist:
            # Security: Don't reveal if email exists
            messages.warning(request, 'If an account with this email exists, a verification code has been sent.')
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


def resend_otp_view(request):
    """Resend OTP to user's email"""
    User = get_user_model()
    user_id = request.session.get('password_reset_user_id')
    
    if not user_id:
        messages.error(request, 'Invalid session. Please start again.')
        return redirect('security:forgot_password')
    
    try:
        user = User.objects.get(id=user_id)
        otp_record, email_sent = create_otp_for_user(user)
        
        if email_sent:
            messages.success(request, 'A new verification code has been sent to your email.')
        else:
            messages.error(request, 'Failed to send email. Please try again.')
            
    except User.DoesNotExist:
        messages.error(request, 'User not found.')
    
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