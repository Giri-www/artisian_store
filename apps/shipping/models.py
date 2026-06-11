"""Shipping model: tracks Shiprocket integration."""
from django.db import models
from django.utils.translation import gettext_lazy as _


class ShipmentTracking(models.Model):
    """Snapshot of tracking events from Shiprocket webhooks."""
    order = models.ForeignKey('orders.Order', on_delete=models.CASCADE, related_name='tracking_events')
    status = models.CharField(max_length=100)
    location = models.CharField(max_length=200, blank=True)
    timestamp = models.DateTimeField()
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('shipment tracking event')
        ordering = ['-timestamp']

    def __str__(self):
        return f'{self.order.order_number} – {self.status}'
