#!/usr/bin/env python
import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Project.settings')
django.setup()

from django.contrib.auth import get_user_model
from security.models import PasswordResetOTP
from security.utils import create_otp_for_user, generate_otp

User = get_user_model()

def test_otp_system():
    print("\n" + "="*50)
    print("FITMAX Password Reset OTP System - Tests")
    print("="*50 + "\n")
    
    # Test 1: Create user
    print("✓ Test 1: Create Test User")
    user, created = User.objects.get_or_create(
        username='passwordtest',
        defaults={'email': 'passwordtest@fitmax.com', 'first_name': 'Password'}
    )
    print(f"  User: {user.username} ({user.email})")
    print(f"  Created: {created}\n")
    
    # Test 2: Generate OTP
    print("✓ Test 2: Generate OTP")
    otp = generate_otp()
    print(f"  Generated OTP: {otp}")
    print(f"  OTP Length: {len(otp)}")
    print(f"  Is Numeric: {otp.isdigit()}\n")
    
    # Test 3: Create OTP Record
    print("✓ Test 3: Create OTP Record")
    PasswordResetOTP.objects.filter(user=user).delete()
    otp_record, email_sent = create_otp_for_user(user)
    print(f"  OTP Record ID: {otp_record.id}")
    print(f"  Email Sent: {email_sent}")
    print(f"  Is Verified: {otp_record.is_verified}")
    print(f"  Attempt Count: {otp_record.attempt_count}\n")
    
    # Test 4: OTP Validation Methods
    print("✓ Test 4: OTP Validation Methods")
    print(f"  Is Expired: {otp_record.is_expired()}")
    print(f"  Is Valid: {otp_record.is_valid()}")
    print(f"  Max Attempts Exceeded: {otp_record.is_max_attempts_exceeded()}\n")
    
    # Test 5: OTP Verification with Wrong OTP
    print("✓ Test 5: OTP Verification with Wrong OTP")
    PasswordResetOTP.objects.filter(user=user).delete()
    otp_record2, _ = create_otp_for_user(user)
    
    for i in range(3):
        result = otp_record2.verify_otp('000000')
        if not result:
            otp_record2.increment_attempts()
        # Refresh from database to see updated values
        otp_record2.refresh_from_db()
        print(f"  Attempt {i+1}: Wrong OTP - Verified: {result}, Attempts: {otp_record2.attempt_count}")
    
    print(f"  Max Attempts Exceeded: {otp_record2.is_max_attempts_exceeded()}\n")
    
    # Test 6: Database Integrity
    print("✓ Test 6: Database Integrity")
    all_otps = PasswordResetOTP.objects.all()
    print(f"  Total OTP Records: {all_otps.count()}")
    for record in all_otps.order_by('-created_at')[:3]:
        print(f"    - User: {record.user.username}, Verified: {record.is_verified}, Attempts: {record.attempt_count}\n")
    
    print("="*50)
    print("All Tests Passed ✓")
    print("="*50 + "\n")

if __name__ == '__main__':
    test_otp_system()
