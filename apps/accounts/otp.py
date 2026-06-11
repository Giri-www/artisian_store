"""
OTP service for phone-based authentication.
- 6-digit OTPs stored hashed in Redis with TTL
- 5-minute expiry
- Max 3 verification attempts
- Resend cooldown 30s
- Rate limit: 3 OTPs per phone per 15 minutes
"""
import hashlib
import hmac
import random
import time
import logging

from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)

OTP_LENGTH = getattr(settings, 'OTP_LENGTH', 6)
OTP_EXPIRY = getattr(settings, 'OTP_EXPIRY_SECONDS', 300)
OTP_MAX_ATTEMPTS = getattr(settings, 'OTP_MAX_ATTEMPTS', 3)
OTP_RESEND_COOLDOWN = getattr(settings, 'OTP_RESEND_COOLDOWN', 30)
OTP_RATE_LIMIT = getattr(settings, 'OTP_RATE_LIMIT', 3)
OTP_RATE_WINDOW = 900  # 15 minutes


def _otp_key(phone: str) -> str:
    return f'otp:hash:{phone}'


def _attempts_key(phone: str) -> str:
    return f'otp:attempts:{phone}'


def _resend_key(phone: str) -> str:
    return f'otp:resend:{phone}'


def _rate_key(phone: str) -> str:
    window = int(time.time()) // OTP_RATE_WINDOW
    return f'otp:rate:{phone}:{window}'


def _hash_otp(otp: str, phone: str) -> str:
    """HMAC-SHA256 hash of OTP with phone as key."""
    return hmac.new(phone.encode(), otp.encode(), hashlib.sha256).hexdigest()


def generate_otp(phone: str) -> tuple[str, bool]:
    """
    Generate and cache an OTP for the given phone number.

    Returns:
        (otp, is_new): otp string, bool indicating if OTP was newly created
                       (False if resend cooldown is active)
    """
    # Check resend cooldown
    if cache.get(_resend_key(phone)):
        ttl = cache.ttl(_resend_key(phone))
        return '', False

    # Check rate limit (3 OTPs per 15 minutes)
    rate_key = _rate_key(phone)
    count = cache.get(rate_key, 0)
    if count >= OTP_RATE_LIMIT:
        return '', False

    # Generate OTP
    otp = ''.join([str(random.SystemRandom().randint(0, 9)) for _ in range(OTP_LENGTH)])
    otp_hash = _hash_otp(otp, phone)

    # Store hashed OTP
    cache.set(_otp_key(phone), otp_hash, timeout=OTP_EXPIRY)
    # Reset attempts
    cache.set(_attempts_key(phone), 0, timeout=OTP_EXPIRY)
    # Set resend cooldown
    cache.set(_resend_key(phone), True, timeout=OTP_RESEND_COOLDOWN)
    # Increment rate limit counter
    pipe_count = cache.get(rate_key, 0) + 1
    cache.set(rate_key, pipe_count, timeout=OTP_RATE_WINDOW)

    logger.info('OTP generated for phone %s', phone[-4:].zfill(len(phone)))
    return otp, True


def verify_otp(phone: str, otp: str) -> tuple[bool, str]:
    """
    Verify the OTP for a given phone number.

    Returns:
        (success, error_message)
    """
    stored_hash = cache.get(_otp_key(phone))
    if not stored_hash:
        return False, 'OTP expired. Please request a new one.'

    attempts = cache.get(_attempts_key(phone), 0)
    if attempts >= OTP_MAX_ATTEMPTS:
        cache.delete(_otp_key(phone))
        return False, 'Too many failed attempts. Please request a new OTP.'

    expected_hash = _hash_otp(otp, phone)
    if not hmac.compare_digest(stored_hash, expected_hash):
        cache.set(_attempts_key(phone), attempts + 1, timeout=OTP_EXPIRY)
        remaining = OTP_MAX_ATTEMPTS - (attempts + 1)
        if remaining <= 0:
            cache.delete(_otp_key(phone))
            return False, 'OTP incorrect. Maximum attempts reached.'
        return False, f'Incorrect OTP. {remaining} attempt(s) remaining.'

    # Valid OTP — clean up
    cache.delete(_otp_key(phone))
    cache.delete(_attempts_key(phone))
    return True, ''


def get_resend_cooldown(phone: str) -> int:
    """Return remaining resend cooldown in seconds (0 if not in cooldown)."""
    ttl = cache.ttl(_resend_key(phone))
    return max(0, ttl) if ttl is not None else 0


def send_otp(phone: str, otp: str) -> bool:
    """
    Send OTP via configured SMS backend.
    Returns True on success.
    """
    backend = getattr(settings, 'SMS_BACKEND', 'console')

    if backend == 'console' or settings.DEBUG:
        logger.info('=== [DEV OTP] Phone: %s OTP: %s ===', phone, otp)
        print(f'\n===== OTP for {phone}: {otp} =====\n')
        return True

    try:
        if backend == 'msg91':
            return _send_via_msg91(phone, otp)
        elif backend == 'twilio':
            return _send_via_twilio(phone, otp)
        elif backend == 'fast2sms':
            return _send_via_fast2sms(phone, otp)
        else:
            logger.error('Unknown SMS backend: %s', backend)
            return False
    except Exception as e:
        logger.exception('SMS send failed for phone %s: %s', phone[-4:], str(e))
        return False


def _send_via_msg91(phone: str, otp: str) -> bool:
    import requests
    from django.conf import settings

    api_key = settings.SMS_API_KEY
    sender_id = getattr(settings, 'MSG91_SENDER_ID', 'ARTISN')
    template_id = getattr(settings, 'MSG91_TEMPLATE_ID', '')

    # Normalize phone: remove +91 or leading 0
    phone_normalized = phone.lstrip('+').lstrip('91')
    if phone_normalized.startswith('0'):
        phone_normalized = phone_normalized[1:]

    payload = {
        'authkey': api_key,
        'mobiles': f'91{phone_normalized}',
        'flow_id': template_id,
        'sender': sender_id,
        'VAR1': otp,
    }

    response = requests.post(
        'https://api.msg91.com/api/v5/flow/',
        json=payload,
        timeout=10
    )
    data = response.json()
    success = data.get('type') == 'success'
    if not success:
        logger.error('MSG91 send failed: %s', data)
    return success


def _send_via_twilio(phone: str, otp: str) -> bool:
    from twilio.rest import Client
    from django.conf import settings

    client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
    message = client.messages.create(
        body=f'Your ArtisanBazaar OTP is {otp}. Valid for 5 minutes. Do not share.',
        from_=settings.TWILIO_PHONE_NUMBER,
        to=f'+91{phone}'
    )
    return message.sid is not None


def _send_via_fast2sms(phone: str, otp: str) -> bool:
    import requests
    from django.conf import settings

    response = requests.post(
        'https://www.fast2sms.com/dev/bulkV2',
        headers={'authorization': settings.SMS_API_KEY},
        data={
            'variables_values': otp,
            'route': 'otp',
            'numbers': phone,
        },
        timeout=10
    )
    data = response.json()
    return data.get('return') is True
