from django.shortcuts import redirect

EXEMPT_PATHS = [
    '/security/login/',
    '/security/register/',
    '/security/logout/',
    '/users/onboarding/',
    '/food/nutrition-progress/',
    '/workouts/',
    '/workouts/complete-day/',
    '/users/profile/',
    '/users/profile/edit/',
    '/users/settings/',
    '/users/admin-settings/',
    '/captcha/',
    '/static/',
    '/fitness-control-9182/',
]


class OnboardingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            path = request.path
            if not any(path.startswith(exempt) for exempt in EXEMPT_PATHS):
                from .models import UserProfile

                try:
                    user_profile = request.user.user_profile
                except UserProfile.DoesNotExist:
                    return redirect('users:onboarding')

                if not user_profile.is_completed:
                    return redirect('users:onboarding')

        return self.get_response(request)
