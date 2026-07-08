from django import forms
from .models import UserProfile


class AdminUserEditForm(forms.Form):
    first_name = forms.CharField(max_length=150, required=True, label='Full Name')
    last_name = forms.CharField(max_length=150, required=True, label='Last Name')
    username = forms.CharField(max_length=150, required=True, label='Username')
    email = forms.EmailField(required=True, label='Email Address')
    is_staff = forms.BooleanField(required=False, label='Admin Access')
    age = forms.IntegerField(required=False, min_value=1, max_value=120, label='Age')
    gender = forms.ChoiceField(required=False, choices=UserProfile.GENDER_CHOICES, label='Gender')
    height_cm = forms.FloatField(required=False, min_value=1, label='Height (cm)')
    weight_kg = forms.FloatField(required=False, min_value=1, label='Weight (kg)')
    fitness_goal = forms.ChoiceField(required=False, choices=UserProfile.FITNESS_GOAL_CHOICES, label='Fitness Goal')
    workout_location = forms.ChoiceField(required=False, choices=UserProfile.WORKOUT_LOCATION_CHOICES, label='Workout Location')

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

    def clean_username(self):
        username = self.cleaned_data.get('username')
        from django.contrib.auth import get_user_model
        User = get_user_model()
        if username:
            existing = User.objects.filter(username__iexact=username).exclude(id=self.user.id if self.user else None)
            if existing.exists():
                raise forms.ValidationError('This username is already in use.')
        return username

    def clean_email(self):
        email = self.cleaned_data.get('email')
        from django.contrib.auth import get_user_model
        User = get_user_model()
        if email:
            existing = User.objects.filter(email__iexact=email).exclude(id=self.user.id if self.user else None)
            if existing.exists():
                raise forms.ValidationError('This email address is already in use.')
        return email


class EmailChangeForm(forms.Form):
    new_email = forms.EmailField(label='New Email Address')
    confirm_new_email = forms.EmailField(label='Confirm New Email Address')

    def __init__(self, *args, **kwargs):
        self.user_id = kwargs.pop('user_id', None)
        super().__init__(*args, **kwargs)

    def clean_new_email(self):
        email = self.cleaned_data.get('new_email')
        if not email:
            return email
        from django.contrib.auth import get_user_model
        User = get_user_model()
        if User.objects.filter(email__iexact=email).exclude(id=self.user_id).exists():
            raise forms.ValidationError('This email address is already in use.')
        return email

    def clean(self):
        cleaned_data = super().clean()
        new_email = cleaned_data.get('new_email')
        confirm_new_email = cleaned_data.get('confirm_new_email')

        if new_email and confirm_new_email and new_email.lower() != confirm_new_email.lower():
            raise forms.ValidationError('The email addresses do not match.')

        return cleaned_data


class ProfilePictureForm(forms.Form):
    profile_picture = forms.ImageField(
        required=False,
        widget=forms.ClearableFileInput(attrs={'accept': 'image/jpeg,image/png'}),
        label='Profile Picture',
    )
    remove_picture = forms.BooleanField(
        required=False,
        label='Remove current profile picture',
    )

    def clean_profile_picture(self):
        picture = self.cleaned_data.get('profile_picture')
        if picture and picture.size > 5 * 1024 * 1024:
            raise forms.ValidationError('Profile picture must be 5 MB or smaller.')
        return picture


class OnboardingForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = [
            'age',
            'gender',
            'height_cm',
            'weight_kg',
            'fitness_goal',
            'fitness_level',
        ]
        widgets = {
            'gender': forms.Select(attrs={'class': 'input-field'}),
            'fitness_goal': forms.Select(attrs={'class': 'input-field'}),
            'fitness_level': forms.Select(attrs={'class': 'input-field'}),
            'age': forms.NumberInput(attrs={'class': 'input-field', 'min': '10', 'max': '120'}),
            'height_cm': forms.NumberInput(attrs={'class': 'input-field', 'step': '0.1', 'min': '50', 'max': '250'}),
            'weight_kg': forms.NumberInput(attrs={'class': 'input-field', 'step': '0.1', 'min': '20', 'max': '300'}),
        }
        labels = {
            'age': 'Age',
            'gender': 'Gender',
            'height_cm': 'Height (cm)',
            'weight_kg': 'Weight (kg)',
            'fitness_goal': 'Fitness Goal',
            'fitness_level': 'Fitness Level',
        }

    def clean_age(self):
        age = self.cleaned_data.get('age')
        if age is not None and age <= 0:
            raise forms.ValidationError('Please enter a valid age.')
        return age

    def clean_height_cm(self):
        height = self.cleaned_data.get('height_cm')
        if height is not None and height <= 0:
            raise forms.ValidationError('Height must be greater than zero.')
        return height

    def clean_weight_kg(self):
        weight = self.cleaned_data.get('weight_kg')
        if weight is not None and weight <= 0:
            raise forms.ValidationError('Weight must be greater than zero.')
        return weight


class WorkoutPreferencesForm(forms.Form):
    WORKOUT_LOCATION_CHOICES = [
        ('Home', 'Home'),
        ('Gym', 'Gym'),
    ]
    WORKOUT_DAYS_CHOICES = [
        ('Monday', 'Monday'),
        ('Tuesday', 'Tuesday'),
        ('Wednesday', 'Wednesday'),
        ('Thursday', 'Thursday'),
        ('Friday', 'Friday'),
        ('Saturday', 'Saturday'),
        ('Sunday', 'Sunday'),
    ]

    workout_location = forms.ChoiceField(
        choices=WORKOUT_LOCATION_CHOICES,
        widget=forms.Select(attrs={'class': 'hidden-select'}),
        label='Workout Location',
        error_messages={'required': 'Please select one workout location.'},
    )
    workout_days = forms.MultipleChoiceField(
        choices=WORKOUT_DAYS_CHOICES,
        widget=forms.SelectMultiple(attrs={'class': 'hidden-select'}),
        label='Workout Days',
        error_messages={'required': 'Please select at least one workout day.'},
    )

    def clean_workout_days(self):
        workout_days = self.cleaned_data.get('workout_days')
        if not workout_days:
            raise forms.ValidationError('Please select at least one workout day.')
        return workout_days


class WorkoutScheduleForm(forms.Form):
    WORKOUT_DAYS_CHOICES = [
        ('Monday', 'Monday'),
        ('Tuesday', 'Tuesday'),
        ('Wednesday', 'Wednesday'),
        ('Thursday', 'Thursday'),
        ('Friday', 'Friday'),
        ('Saturday', 'Saturday'),
        ('Sunday', 'Sunday'),
    ]

    workout_days = forms.MultipleChoiceField(
        choices=WORKOUT_DAYS_CHOICES,
        required=False,
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'schedule-checkbox'}),
        label='Workout Days',
    )

    def clean_workout_days(self):
        workout_days = self.cleaned_data.get('workout_days') or []
        if not workout_days:
            raise forms.ValidationError('Please select at least one workout day.')
        return workout_days


class ProfileEditForm(OnboardingForm):
    workout_location = forms.ChoiceField(
        choices=UserProfile.WORKOUT_LOCATION_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'input-field'}),
        label='Workout Location',
    )


class WorkoutLocationForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['workout_location', 'home_equipment']
        widgets = {
            'workout_location': forms.Select(attrs={'class': 'input-field', 'id': 'id_workout_location'}),
            'home_equipment': forms.Select(attrs={'class': 'input-field', 'id': 'id_home_equipment'}),
        }
        labels = {
            'workout_location': 'Workout Location',
            'home_equipment': 'Equipment Available',
        }

