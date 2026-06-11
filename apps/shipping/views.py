"""Shipping views: pincode serviceability check."""
from django.http import JsonResponse
from django.views.decorators.http import require_GET


@require_GET
def check_serviceability(request):
    pincode = request.GET.get('pincode', '').strip()
    if not pincode or not pincode.isdigit() or len(pincode) != 6:
        return JsonResponse({'serviceable': False, 'error': 'Invalid pincode.'})

    try:
        from .shiprocket import check_pincode_serviceability
        from django.conf import settings
        # Use a default seller pincode (set in settings or .env)
        seller_pincode = getattr(settings, 'SELLER_PINCODE', '700001')
        result = check_pincode_serviceability(seller_pincode, pincode)
        available_couriers = result.get('data', {}).get('available_courier_companies', [])
        return JsonResponse({
            'serviceable': len(available_couriers) > 0,
            'couriers': len(available_couriers),
        })
    except Exception as e:
        # Gracefully degrade — don't block checkout
        return JsonResponse({'serviceable': True, 'error': 'Could not verify serviceability.'})
