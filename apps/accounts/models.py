"""
Accounts models: User, Address.
"""
import random
import string
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _


def generate_referral_code():
    """Generate a unique 8-character alphanumeric referral code."""
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))


class User(AbstractUser):
    """
    Custom user model supporting phone-based authentication.
    Phone + OTP is the primary login method.
    """
    phone = models.CharField(_('phone number'), max_length=15, blank=True, db_index=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True)
    date_of_birth = models.DateField(_('date of birth'), null=True, blank=True)
    is_verified = models.BooleanField(_('phone verified'), default=False)
    referral_code = models.CharField(max_length=10, unique=True, blank=True)
    referred_by = models.ForeignKey(
        'self', null=True, blank=True,
        on_delete=models.SET_NULL, related_name='referrals'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('user')
        verbose_name_plural = _('users')
        indexes = [
            models.Index(fields=['phone']),
            models.Index(fields=['email']),
        ]

    def __str__(self):
        return self.get_full_name() or self.email or self.phone or self.username

    def save(self, *args, **kwargs):
        if not self.referral_code:
            self.referral_code = generate_referral_code()
            # Ensure uniqueness
            while User.objects.filter(referral_code=self.referral_code).exists():
                self.referral_code = generate_referral_code()
        super().save(*args, **kwargs)

    @property
    def display_name(self):
        return self.get_full_name() or self.email or f'+91{self.phone}'

    @property
    def has_phone(self):
        return bool(self.phone)

    def get_default_address(self):
        return self.addresses.filter(is_default=True).first() or self.addresses.first()


# Indian states and UTs for reliable GST determination
INDIAN_STATES = [
    ('AN', 'Andaman and Nicobar Islands'),
    ('AP', 'Andhra Pradesh'),
    ('AR', 'Arunachal Pradesh'),
    ('AS', 'Assam'),
    ('BR', 'Bihar'),
    ('CH', 'Chandigarh'),
    ('CG', 'Chhattisgarh'),
    ('DH', 'Dadra and Nagar Haveli and Daman and Diu'),
    ('DL', 'Delhi'),
    ('GA', 'Goa'),
    ('GJ', 'Gujarat'),
    ('HR', 'Haryana'),
    ('HP', 'Himachal Pradesh'),
    ('JK', 'Jammu and Kashmir'),
    ('JH', 'Jharkhand'),
    ('KA', 'Karnataka'),
    ('KL', 'Kerala'),
    ('LA', 'Ladakh'),
    ('LD', 'Lakshadweep'),
    ('MP', 'Madhya Pradesh'),
    ('MH', 'Maharashtra'),
    ('MN', 'Manipur'),
    ('ML', 'Meghalaya'),
    ('MZ', 'Mizoram'),
    ('NL', 'Nagaland'),
    ('OD', 'Odisha'),
    ('PY', 'Puducherry'),
    ('PB', 'Punjab'),
    ('RJ', 'Rajasthan'),
    ('SK', 'Sikkim'),
    ('TN', 'Tamil Nadu'),
    ('TG', 'Telangana'),
    ('TR', 'Tripura'),
    ('UP', 'Uttar Pradesh'),
    ('UK', 'Uttarakhand'),
    ('WB', 'West Bengal'),
]


class Address(models.Model):
    """User delivery/billing address."""
    ADDRESS_TYPES = [
        ('HOME', _('Home')),
        ('WORK', _('Work')),
        ('OTHER', _('Other')),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='addresses')
    label = models.CharField(max_length=20, choices=ADDRESS_TYPES, default='HOME')
    full_name = models.CharField(_('full name'), max_length=100)
    phone = models.CharField(_('phone'), max_length=15)
    line1 = models.CharField(_('address line 1'), max_length=200)
    line2 = models.CharField(_('address line 2'), max_length=200, blank=True)
    city = models.CharField(_('city'), max_length=100)
    state = models.CharField(_('state'), max_length=50, choices=INDIAN_STATES)
    pincode = models.CharField(_('pincode'), max_length=6)
    is_default = models.BooleanField(_('set as default'), default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('address')
        verbose_name_plural = _('addresses')
        ordering = ['-is_default', '-created_at']

    def __str__(self):
        return f'{self.full_name} – {self.city}, {self.get_state_display()}'

    def save(self, *args, **kwargs):
        # Ensure only one default address per user
        if self.is_default:
            Address.objects.filter(user=self.user, is_default=True).exclude(pk=self.pk).update(is_default=False)
        super().save(*args, **kwargs)

    def to_dict(self):
        """Return address as dict snapshot for order storage."""
        return {
            'full_name': self.full_name,
            'phone': self.phone,
            'line1': self.line1,
            'line2': self.line2,
            'city': self.city,
            'state': self.state,
            'state_display': self.get_state_display(),
            'pincode': self.pincode,
        }
