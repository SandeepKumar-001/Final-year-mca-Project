from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import CustomUser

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
            raise forms.ValidationError("Email already registered.")
        return email
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].widget.attrs.update({'class': 'form-input'})
        self.fields['password2'].widget.attrs.update({'class': 'form-input'})

from .models import UploadedNote

class NoteUploadForm(forms.ModelForm):

    SUMMARY_CHOICES = [
        ("bullet", "Bullet Point Study Notes"),
        ("section", "Section-wise Academic Notes"),
        ("revision", "Concise Exam Revision Sheet"),
    ]

    summary_type = forms.ChoiceField(
        choices=SUMMARY_CHOICES,
        widget=forms.Select(attrs={'class': 'form-input'})
    )

    class Meta:
        model = UploadedNote
        fields = ['title', 'pdf_file', 'summary_type']