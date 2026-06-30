from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
import hashlib


class PasswordResetOTP(models.Model):
    """Model to store password reset OTP"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='password_reset_otps')
    otp_hash = models.CharField(max_length=255)  # Hashed OTP
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_verified = models.BooleanField(default=False)
    attempt_count = models.IntegerField(default=0)
    max_attempts = 5
    
    class Meta:
        ordering = ['-created_at']
    
    def save(self, *args, **kwargs):
        if not self.expires_at:
            self.expires_at = timezone.now() + timedelta(minutes=5)
        super().save(*args, **kwargs)
    
    @staticmethod
    def hash_otp(otp):
        """Hash OTP for secure storage"""
        return hashlib.sha256(otp.encode()).hexdigest()
    
    def verify_otp(self, otp):
        """Verify if the provided OTP matches the stored hash"""
        return hashlib.sha256(otp.encode()).hexdigest() == self.otp_hash
    
    def is_expired(self):
        """Check if OTP has expired"""
        return timezone.now() > self.expires_at
    
    def is_valid(self):
        """Check if OTP is still valid (not expired and not used)"""
        return not self.is_expired() and not self.is_verified
    
    def increment_attempts(self):
        """Increment attempt count"""
        self.attempt_count += 1
        self.save()
    
    def is_max_attempts_exceeded(self):
        """Check if max attempts exceeded"""
        return self.attempt_count >= self.max_attempts


class EmailChangeOTP(models.Model):
    """Model to store OTPs for email change verification."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='email_change_otps')
    new_email = models.EmailField()
    otp_hash = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_verified = models.BooleanField(default=False)
    attempt_count = models.IntegerField(default=0)
    max_attempts = 5

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.expires_at:
            self.expires_at = timezone.now() + timedelta(minutes=5)
        super().save(*args, **kwargs)

    @staticmethod
    def hash_otp(otp):
        return hashlib.sha256(otp.encode()).hexdigest()

    def verify_otp(self, otp):
        return hashlib.sha256(otp.encode()).hexdigest() == self.otp_hash

    def is_expired(self):
        return timezone.now() > self.expires_at

    def is_valid(self):
        return not self.is_expired() and not self.is_verified

    def increment_attempts(self):
        self.attempt_count += 1
        self.save()

    def is_max_attempts_exceeded(self):
        return self.attempt_count >= self.max_attempts

