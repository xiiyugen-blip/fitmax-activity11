import random
import string
from django.core.mail import send_mail
from django.conf import settings
from .models import PasswordResetOTP, EmailChangeOTP


def generate_otp():
    """Generate a random 6-digit OTP"""
    return ''.join(random.choices(string.digits, k=6))


def send_otp_email(user, otp, recipient_email=None):
    """Send OTP to the user's email for two-step verification."""
    recipient = (recipient_email or getattr(user, 'email', '')).strip()
    if not recipient:
        print(f"Error sending OTP: no email address configured for user {user.pk}")
        return False

    subject = 'Your FITMAX Verification Code'

    message = f"""Hello {user.first_name or user.username},

We received a request to verify your FITMAX account.

Your One-Time Password (OTP) is:

{otp}

This code is valid for 5 minutes. Do not share this code with anyone.

If you did not request this verification, please ignore this email. Your account remains secure.

Best regards,
FITMAX Team
"""

    html_message = f"""
    <html>
        <body style="font-family: Arial, sans-serif; background-color: #f5f5f5; padding: 20px;">
            <div style="max-width: 600px; margin: 0 auto; background-color: white; padding: 30px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1);">
                <h2 style="color: #0f172a; margin-bottom: 20px;">Verify Your Account</h2>

                <p style="color: #333; font-size: 16px;">Hello {user.first_name or user.username},</p>

                <p style="color: #333; font-size: 16px;">We received a request to verify your FITMAX account.</p>

                <div style="background-color: #0f172a; padding: 20px; border-radius: 8px; text-align: center; margin: 30px 0;">
                    <p style="color: #38bdf8; font-size: 14px; margin: 0 0 10px 0;">Your One-Time Password (OTP):</p>
                    <p style="color: #ffffff; font-size: 32px; font-weight: bold; letter-spacing: 4px; margin: 0;">{otp}</p>
                    <p style="color: #cbd5e1; font-size: 14px; margin: 10px 0 0 0;">Valid for 5 minutes</p>
                </div>

                <p style="color: #666; font-size: 14px;">If you did not request this verification, please ignore this email. Your account remains secure.</p>

                <p style="color: #999; font-size: 12px; margin-top: 30px; border-top: 1px solid #ddd; padding-top: 20px;">
                    Best regards,<br>
                    FITMAX Team
                </p>
            </div>
        </body>
    </html>
    """
    
    try:
        sent_count = send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [recipient],
            html_message=html_message,
            fail_silently=False,
        )
        if sent_count == 0:
            print(f"Error sending OTP email: no messages were delivered to {recipient}")
            return False
        return True
    except Exception as e:
        print(f"Error sending email: {e}")
        return False


def create_otp_for_user(user, recipient_email=None):
    """Create and send OTP for password reset."""
    recipient = (recipient_email or getattr(user, 'email', '')).strip()
    if not recipient:
        print(f"create_otp_for_user failed: no email for user {user.pk}")
        return None, False

    otp = generate_otp()
    otp_hash = PasswordResetOTP.hash_otp(otp)
    email_sent = send_otp_email(user, otp, recipient_email=recipient)
    if not email_sent:
        return None, False

    PasswordResetOTP.objects.filter(user=user, is_verified=False).delete()
    otp_record = PasswordResetOTP.objects.create(user=user, otp_hash=otp_hash)
    return otp_record, True


def send_email_change_otp_email(user, new_email, otp):
    subject = 'Verify Your New Email Address'
    message = f"""Hello {user.first_name or user.username},

We received a request to update the email address for your FITMAX account.

Your verification code is:

{otp}

This code is valid for 5 minutes. Please do not share it with anyone.

Best regards,
FITMAX Team
"""
    html_message = f"""
    <html>
        <body style="font-family: Arial, sans-serif; background-color: #f5f5f5; padding: 20px;">
            <div style="max-width: 600px; margin: 0 auto; background-color: white; padding: 30px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1);">
                <h2 style="color: #0f172a; margin-bottom: 20px;">Verify Your New Email Address</h2>
                <p style="color: #333; font-size: 16px;">Hello {user.first_name or user.username},</p>
                <p style="color: #333; font-size: 16px;">We received a request to update the email address for your FITMAX account to <strong>{new_email}</strong>.</p>
                <div style="background-color: #0f172a; padding: 20px; border-radius: 8px; text-align: center; margin: 30px 0;">
                    <p style="color: #38bdf8; font-size: 14px; margin: 0 0 10px 0;">Your verification code:</p>
                    <p style="color: #ffffff; font-size: 32px; font-weight: bold; letter-spacing: 4px; margin: 0;">{otp}</p>
                    <p style="color: #cbd5e1; font-size: 14px; margin: 10px 0 0 0;">Valid for 5 minutes</p>
                </div>
                <p style="color: #666; font-size: 14px;">If you did not request this change, please ignore this message.</p>
            </div>
        </body>
    </html>
    """
    try:
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [new_email], html_message=html_message, fail_silently=False)
        return True
    except Exception as e:
        print(f"Error sending email change verification: {e}")
        return False


def create_email_change_otp_for_user(user, new_email):
    EmailChangeOTP.objects.filter(user=user, is_verified=False).delete()
    otp = generate_otp()
    otp_hash = EmailChangeOTP.hash_otp(otp)
    otp_record = EmailChangeOTP.objects.create(user=user, new_email=new_email, otp_hash=otp_hash)
    email_sent = send_email_change_otp_email(user, new_email, otp)
    return otp_record, email_sent
