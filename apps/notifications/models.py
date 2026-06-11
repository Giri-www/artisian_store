"""Notifications model."""
from django.db import models
from django.utils.translation import gettext_lazy as _


class Notification(models.Model):
    TYPES = [
        ('ORDER', _('Order Update')),
        ('PAYMENT', _('Payment')),
        ('PROMO', _('Promotion')),
        ('SYSTEM', _('System')),
    ]

    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=10, choices=TYPES, default='SYSTEM')
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    link = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('notification')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user} – {self.title}'
