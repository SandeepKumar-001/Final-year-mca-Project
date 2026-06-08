from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import CustomUser
import re

class CustomUserRegistrationForm(UserCreationForm):

    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'class': 'form-input'})
    )

    class Meta:
        model = CustomUser
        fields = (
            'full_name',
            'username',
            'age',
            'phone_number',
            'email',
            'password1',
            'password2',
        )

        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-input'}),
            'username': forms.TextInput(attrs={'class': 'form-input'}),
            'age': forms.NumberInput(attrs={'class': 'form-input'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-input'}),
        }

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if CustomUser.objects.filter(email=email).exists():
            raise forms.ValidationError("This email address is already registered. Please use a different email.")
        return email

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if CustomUser.objects.filter(username=username).exists():
            raise forms.ValidationError("This username is already taken. Please choose a different username.")
        if len(username) < 3:
            raise forms.ValidationError("Username must be at least 3 characters long.")
        if not re.match(r'^[a-zA-Z0-9_]+$', username):
            raise forms.ValidationError("Username can only contain letters, numbers, and underscores.")
        return username

    def clean_phone_number(self):
        phone_number = self.cleaned_data.get('phone_number')
        if phone_number:
            # Remove any non-digit characters for validation
            digits_only = re.sub(r'[^\d]', '', phone_number)
            if len(digits_only) < 10:
                raise forms.ValidationError("Phone number must be at least 10 digits long.")
            if len(digits_only) > 15:
                raise forms.ValidationError("Phone number cannot be more than 15 digits long.")
        return phone_number

    def clean_age(self):
        age = self.cleaned_data.get('age')
        if age and age < 13:
            raise forms.ValidationError("You must be at least 13 years old to register.")
        if age and age > 120:
            raise forms.ValidationError("Please enter a valid age.")
        return age

    def clean_full_name(self):
        full_name = self.cleaned_data.get('full_name')
        if full_name and len(full_name.strip()) < 2:
            raise forms.ValidationError("Full name must be at least 2 characters long.")
        if full_name and not re.match(r'^[a-zA-Z\s]+$', full_name):
            raise forms.ValidationError("Full name can only contain letters and spaces.")
        return full_name.strip()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].widget.attrs.update({'class': 'form-input'})
        self.fields['password2'].widget.attrs.update({'class': 'form-input'})
        
        # Add placeholder attributes for better UX
        self.fields['full_name'].widget.attrs.update({'placeholder': 'Enter your full name'})
        self.fields['username'].widget.attrs.update({'placeholder': 'Choose a username'})
        self.fields['age'].widget.attrs.update({'placeholder': 'Enter your age'})
        self.fields['phone_number'].widget.attrs.update({'placeholder': 'Enter your phone number'})
        self.fields['email'].widget.attrs.update({'placeholder': 'Enter your email address'})
        self.fields['password1'].widget.attrs.update({'placeholder': 'Create a password'})
        self.fields['password2'].widget.attrs.update({'placeholder': 'Confirm your password'})

from .models import UploadedNote

class NoteUploadForm(forms.ModelForm):

    SUMMARY_CHOICES = [
        ("bullet", "📚 Bullet Point Study Notes"),
        ("section", "📖 Section-wise Academic Notes"),
        ("revision", "🔥 Concise Exam Revision Sheet"),
        ("detailed", "📋 Comprehensive Detailed Notes"),
        ("executive", "⚡ Executive Summary"),
        ("standard", "📝 Standard Summary"),
    ]

    summary_type = forms.ChoiceField(
        choices=SUMMARY_CHOICES,
        widget=forms.Select(attrs={'class': 'form-input'})
    )

    class Meta:
        model = UploadedNote
        fields = ['title', 'pdf_file', 'summary_type']