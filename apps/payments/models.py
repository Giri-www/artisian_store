"""
Payments model: one row per payment attempt for idempotency, refunds, webhooks.
"""
from django.db import models
from django.utils.translation import gettext_lazy as _


class Payment(models.Model):
    STATUS = [
        ('CREATED', _('Created')),
        ('AUTHORIZED', _('Authorized')),
        ('CAPTURED', _('Captured')),
        ('FAILED', _('Failed')),
        ('REFUND_INITIATED', _('Refund Initiated')),
        ('REFUNDED', _('Refunded')),
    ]

    order = models.ForeignKey(
        'orders.Order', on_delete=models.PROTECT, related_name='payments'
    )
    razorpay_order_id = models.CharField(max_length=50, db_index=True)
    razorpay_payment_id = models.CharField(max_length=50, blank=True, db_index=True)
    razorpay_signature = models.CharField(max_length=200, blank=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS, default='CREATED', db_index=True)
    method = models.CharField(max_length=30, blank=True)  # upi/card/netbanking/wallet
    refund_id = models.CharField(max_length=50, blank=True)
    raw_webhook_payload = models.JSONField(default=dict, blank=True)  # full audit trail
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('payment')
        verbose_name_plural = _('payments')
        ordering = ['-created_at']

    def __str__(self):
        return f'Payment {self.razorpay_order_id} – {self.status}'
