"""
Account forms: OTP login, registration, profile, address.
"""
import re
from django import forms
from django.contrib.auth import authenticate
from django.utils.translation import gettext_lazy as _

from .models import User, Address, INDIAN_STATES


def validate_indian_phone(phone: str) -> str:
    """Validate and normalize Indian phone number."""
    phone = re.sub(r'[\s\-\(\)]', '', phone)
    if phone.startswith('+91'):
        phone = phone[3:]
    elif phone.startswith('91') and len(phone) == 12:
        phone = phone[2:]
    if not re.match(r'^[6-9]\d{9}$', phone):
        raise forms.ValidationError(_('Enter a valid 10-digit Indian mobile number.'))
    return phone


class PhoneLoginForm(forms.Form):
    """Step 1: Request OTP by entering phone number."""
    phone = forms.CharField(
        max_length=15,
        widget=forms.TextInput(attrs={
            'placeholder': '10-digit mobile number',
            'inputmode': 'numeric',
            'autocomplete': 'tel',
            'class': 'form-input',
        }),
        label=_('Mobile Number'),
    )

    def clean_phone(self):
        return validate_indian_phone(self.cleaned_data['phone'])


class OTPVerifyForm(forms.Form):
    """Step 2: Enter OTP to verify."""
    phone = forms.CharField(widget=forms.HiddenInput())
    otp = forms.CharField(
        max_length=6,
        min_length=6,
        widget=forms.TextInput(attrs={
            'placeholder': '000000',
            'inputmode': 'numeric',
            'autocomplete': 'one-time-code',
            'class': 'form-input text-center text-2xl tracking-widest',
            'maxlength': '6',
            'pattern': '[0-9]{6}',
        }),
        label=_('Enter OTP'),
    )

    def clean_otp(self):
        otp = self.cleaned_data['otp']
        if not otp.isdigit():
            raise forms.ValidationError(_('OTP must contain only digits.'))
        return otp


class UserRegistrationForm(forms.ModelForm):
    """Extended profile form after OTP verification for new users."""
    first_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'First name'}),
    )
    last_name = forms.CharField(
        max_length=150, required=False,
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Last name (optional)'}),
    )
    email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={'class': 'form-input', 'placeholder': 'Email (optional)'}),
    )
    referral_code = forms.CharField(
        max_length=10, required=False,
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Referral code (optional)'}),
    )

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']


class PhoneChangeForm(forms.Form):
    """Request OTP to add/change phone number."""
    phone = forms.CharField(
        max_length=15,
        widget=forms.TextInput(attrs={
            'placeholder': '10-digit mobile number',
            'inputmode': 'numeric',
            'autocomplete': 'tel',
            'class': 'form-input',
            'autofocus': True,
        }),
        label=_('New Mobile Number'),
    )

    def __init__(self, *args, current_phone=None, **kwargs):
        self.current_phone = current_phone
        super().__init__(*args, **kwargs)

    def clean_phone(self):
        phone = validate_indian_phone(self.cleaned_data['phone'])
        if self.current_phone and phone == self.current_phone:
            raise forms.ValidationError(_('This is already your current phone number.'))
        if User.objects.filter(phone=phone).exists():
            raise forms.ValidationError(_('This phone number is already registered with another account.'))
        return phone


class ProfileUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'date_of_birth', 'avatar']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-input'}),
            'last_name': forms.TextInput(attrs={'class': 'form-input'}),
            'email': forms.EmailInput(attrs={'class': 'form-input'}),
            'date_of_birth': forms.DateInput(attrs={'class': 'form-input', 'type': 'date'}),
        }

    def clean_email(self):
        email = self.cleaned_data.get('email', '')
        if email and User.objects.filter(email=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError(_('This email is already registered.'))
        return email


class AddressForm(forms.ModelForm):
    class Meta:
        model = Address
        fields = ['label', 'full_name', 'phone', 'line1', 'line2', 'city', 'state', 'pincode', 'is_default']
        widgets = {
            'label': forms.Select(attrs={'class': 'form-input'}),
            'full_name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Full name'}),
            'phone': forms.TextInput(attrs={'class': 'form-input', 'placeholder': '10-digit mobile', 'inputmode': 'numeric'}),
            'line1': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'House no., building, street'}),
            'line2': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Area, colony, landmark (optional)'}),
            'city': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'City'}),
            'state': forms.Select(attrs={'class': 'form-input'}),
            'pincode': forms.TextInput(attrs={'class': 'form-input', 'placeholder': '6-digit pincode', 'inputmode': 'numeric', 'maxlength': '6'}),
            'is_default': forms.CheckboxInput(attrs={'class': 'w-4 h-4 accent-primary'}),
        }

    def clean_phone(self):
        return validate_indian_phone(self.cleaned_data['phone'])

    def clean_pincode(self):
        pincode = self.cleaned_data['pincode']
        if not re.match(r'^\d{6}$', pincode):
            raise forms.ValidationError(_('Enter a valid 6-digit pincode.'))
        return pincode
