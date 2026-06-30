from django import forms
from .models import UserProfile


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


class ProfileEditForm(OnboardingForm):
    pass
