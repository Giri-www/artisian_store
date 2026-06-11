from django.contrib import admin
from .models import ShipmentTracking


@admin.register(ShipmentTracking)
class ShipmentTrackingAdmin(admin.ModelAdmin):
    list_display = ['order', 'status', 'location', 'timestamp']
    raw_id_fields = ['order']
