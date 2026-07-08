import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from django.utils import timezone as django_timezone

logger = logging.getLogger(__name__)


def _get_firestore_client():
    try:
        from firebase_config import db
    except Exception as exc:  # pragma: no cover - defensive fallback
        logger.warning('Firebase Firestore is unavailable: %s', exc)
        return None
    return db


def _get_firebase_uid(user) -> str:
    if not user:
        return ''
    stored_uid = getattr(user, 'firebase_uid', None) or getattr(getattr(user, 'user_profile', None), 'firebase_uid', None)
    if stored_uid:
        return str(stored_uid)
    return str(getattr(user, 'pk', ''))


def _get_profile_image_url(user_profile, request=None) -> str:
    if user_profile and getattr(user_profile, 'profile_picture', None):
        try:
            url = user_profile.profile_picture.url
            if url:
                return url
        except Exception:
            pass
    if request is not None:
        try:
            return request.build_absolute_uri('/static/images/fitmax-logo.png')
        except Exception:
            return '/static/images/fitmax-logo.png'
    return '/static/images/fitmax-logo.png'


def _build_user_firestore_payload(user, user_profile=None, request=None) -> Dict[str, Any]:
    if user_profile is None:
        try:
            user_profile = getattr(user, 'user_profile', None)
        except Exception:
            user_profile = None

    full_name = user.get_full_name() if getattr(user, 'get_full_name', None) else ''
    if not full_name:
        full_name = getattr(user, 'username', '') or ''

    workout_days = []
    if user_profile is not None:
        raw_workout_days = getattr(user_profile, 'workout_days', None) or []
        if isinstance(raw_workout_days, (list, tuple, set)):
            workout_days = [str(day) for day in raw_workout_days]
        elif raw_workout_days:
            workout_days = [str(raw_workout_days)]

    return {
        'uid': _get_firebase_uid(user),
        'fullName': full_name,
        'email': getattr(user, 'email', ''),
        'profileImage': _get_profile_image_url(user_profile, request=request),
        'gender': getattr(user_profile, 'gender', '') or '',
        'age': getattr(user_profile, 'age', None),
        'height': getattr(user_profile, 'height_cm', None),
        'weight': getattr(user_profile, 'weight_kg', None),
        'fitnessGoal': getattr(user_profile, 'fitness_goal', '') or '',
        'workoutLocation': getattr(user_profile, 'workout_location', '') or '',
        'equipmentAvailable': getattr(user_profile, 'home_equipment', '') or '',
        'selectedWorkoutDays': workout_days,
        'createdAt': getattr(user, 'date_joined', django_timezone.now()),
        'updatedAt': django_timezone.now(),
        'role': 'admin' if getattr(user, 'is_staff', False) or getattr(user, 'is_superuser', False) else 'user',
    }


def ensure_firebase_auth_user(user, password=None):
    try:
        from firebase_admin import auth as firebase_auth
    except Exception as exc:  # pragma: no cover - defensive fallback
        logger.warning('Firebase Auth is unavailable: %s', exc)
        return None

    email = getattr(user, 'email', '') or ''
    if not email:
        return None

    try:
        try:
            existing_user = firebase_auth.get_user_by_email(email)
            return existing_user.uid
        except Exception:
            pass

        create_kwargs = {'email': email, 'display_name': user.get_full_name() or user.username}
        if password:
            create_kwargs['password'] = password
        created_user = firebase_auth.create_user(**create_kwargs)
        return created_user.uid
    except Exception as exc:  # pragma: no cover - defensive fallback
        logger.warning('Unable to create Firebase Auth user for %s: %s', user, exc)
        return None


def sync_user_to_firestore(user, user_profile=None, request=None, password=None):
    if not user or not getattr(user, 'is_authenticated', True):
        return None

    db = _get_firestore_client()
    if db is None:
        return None

    firebase_uid = ensure_firebase_auth_user(user, password=password) or _get_firebase_uid(user)
    if not firebase_uid:
        return None

    payload = _build_user_firestore_payload(user, user_profile=user_profile, request=request)
    payload['uid'] = firebase_uid
    payload['updatedAt'] = datetime.now(timezone.utc)

    try:
        db.collection('users').document(firebase_uid).set(payload, merge=True)
        return payload
    except Exception as exc:  # pragma: no cover - defensive fallback
        logger.warning('Unable to sync user to Firestore for %s: %s', user, exc)
        return None


def get_user_firestore_profile(user):
    if not user or not getattr(user, 'is_authenticated', True):
        return None

    db = _get_firestore_client()
    if db is None:
        return None

    firebase_uid = _get_firebase_uid(user)
    if not firebase_uid:
        return None

    try:
        doc = db.collection('users').document(firebase_uid).get()
        if doc.exists:
            return doc.to_dict() or {}
    except Exception as exc:  # pragma: no cover - defensive fallback
        logger.warning('Unable to read Firestore profile for %s: %s', user, exc)
    return None
