"""
Shiprocket API client with auto-token refresh.
Token expires ~every 10 days — cached in Redis with TTL.
"""
import logging
import requests
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)

SHIPROCKET_BASE_URL = 'https://apiv2.shiprocket.in/v1/external'
TOKEN_CACHE_KEY = 'shiprocket_token'
TOKEN_TTL = 86400 * 9  # 9 days (refresh before 10-day expiry)


def get_token() -> str:
    """Get Shiprocket auth token, refreshing if expired."""
    token = cache.get(TOKEN_CACHE_KEY)
    if not token:
        token = _login()
        cache.set(TOKEN_CACHE_KEY, token, timeout=TOKEN_TTL)
    return token


def _login() -> str:
    """Login to Shiprocket and return JWT token."""
    response = requests.post(
        f'{SHIPROCKET_BASE_URL}/auth/login',
        json={
            'email': settings.SHIPROCKET_EMAIL,
            'password': settings.SHIPROCKET_PASSWORD,
        },
        timeout=15
    )
    response.raise_for_status()
    data = response.json()
    token = data.get('token', '')
    if not token:
        raise ValueError(f'Shiprocket login failed: {data}')
    logger.info('Shiprocket token refreshed.')
    return token


def _request(method: str, endpoint: str, **kwargs) -> dict:
    """Make authenticated request, retry once on 401."""
    token = get_token()
    headers = {'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'}
    response = requests.request(method, f'{SHIPROCKET_BASE_URL}{endpoint}', headers=headers, timeout=30, **kwargs)

    if response.status_code == 401:
        # Token expired — force refresh
        cache.delete(TOKEN_CACHE_KEY)
        token = get_token()
        headers['Authorization'] = f'Bearer {token}'
        response = requests.request(method, f'{SHIPROCKET_BASE_URL}{endpoint}', headers=headers, timeout=30, **kwargs)

    response.raise_for_status()
    return response.json()


def create_order(order) -> dict:
    """Create Shiprocket order from Django Order."""
    items = list(order.items.select_related('product').all())
    shipping_addr = order.shipping_address

    payload = {
        'order_id': order.order_number,
        'order_date': order.created_at.strftime('%Y-%m-%d %H:%M'),
        'pickup_location': 'Primary',
        'billing_customer_name': shipping_addr.get('full_name', ''),
        'billing_last_name': '',
        'billing_address': shipping_addr.get('line1', ''),
        'billing_address_2': shipping_addr.get('line2', ''),
        'billing_city': shipping_addr.get('city', ''),
        'billing_pincode': shipping_addr.get('pincode', ''),
        'billing_state': shipping_addr.get('state_display', shipping_addr.get('state', '')),
        'billing_country': 'India',
        'billing_email': order.user.email or '',
        'billing_phone': shipping_addr.get('phone', order.user.phone or ''),
        'shipping_is_billing': True,
        'order_items': [
            {
                'name': item.product_name,
                'sku': item.product_sku,
                'units': item.quantity,
                'selling_price': float(item.unit_price),
                'hsn': item.product.hsn_code if hasattr(item, 'product') else '',
            }
            for item in items
        ],
        'payment_method': 'Prepaid',
        'sub_total': float(order.total),
        'length': 15,
        'breadth': 15,
        'height': 10,
        'weight': sum(item.product.weight_grams for item in items) / 1000.0,
    }
    return _request('POST', '/orders/create/adhoc', json=payload)


def check_pincode_serviceability(pickup_pincode: str, delivery_pincode: str, weight_kg: float = 0.5) -> dict:
    """Check if a pincode is serviceable by any courier."""
    return _request('GET', '/courier/serviceability/', params={
        'pickup_postcode': pickup_pincode,
        'delivery_postcode': delivery_pincode,
        'cod': 0,
        'weight': weight_kg,
    })
