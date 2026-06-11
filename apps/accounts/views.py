"""
Account views: OTP auth, profile, address management.
"""
import logging
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_POST
from django_ratelimit.decorators import ratelimit

from .forms import PhoneLoginForm, OTPVerifyForm, UserRegistrationForm, ProfileUpdateForm, AddressForm, PhoneChangeForm
from .models import User, Address
from .otp import generate_otp, verify_otp, send_otp, get_resend_cooldown
from apps.orders.cart import merge_guest_cart

logger = logging.getLogger(__name__)


def lockout_response(request, credentials, *args, **kwargs):
    """django-axes lockout handler."""
    return render(request, 'accounts/lockout.html', status=429)


@ratelimit(key='ip', rate='10/m', method='POST', block=True)
def request_otp_view(request):
    """Step 1: Request OTP. Renders phone input form."""
    if request.user.is_authenticated:
        return redirect('/')

    if request.method == 'POST':
        form = PhoneLoginForm(request.POST)
        if form.is_valid():
            phone = form.cleaned_data['phone']
            otp, created = generate_otp(phone)

            if not created:
                cooldown = get_resend_cooldown(phone)
                if request.headers.get('HX-Request'):
                    return JsonResponse({'error': f'Please wait {cooldown}s before requesting another OTP.'}, status=429)
                form.add_error('phone', f'Please wait {cooldown} seconds before requesting another OTP.')
                return render(request, 'accounts/otp_request.html', {'form': form})

            sent = send_otp(phone, otp)
            if not sent:
                form.add_error(None, 'Failed to send OTP. Please try again.')
                return render(request, 'accounts/otp_request.html', {'form': form})

            if request.headers.get('HX-Request'):
                return render(request, 'accounts/partials/otp_verify_form.html', {
                    'phone': phone,
                    'verify_form': OTPVerifyForm(initial={'phone': phone}),
                })

            request.session['otp_phone'] = phone
            return redirect('accounts:verify_otp')
        return render(request, 'accounts/otp_request.html', {'form': form})

    form = PhoneLoginForm()
    return render(request, 'accounts/otp_request.html', {'form': form})


@ratelimit(key='ip', rate='20/m', method='POST', block=True)
def verify_otp_view(request):
    """Step 2: Verify OTP and log in / register user."""
    if request.user.is_authenticated:
        return redirect('/')

    if request.method == 'POST':
        form = OTPVerifyForm(request.POST)
        if form.is_valid():
            phone = form.cleaned_data['phone']
            otp = form.cleaned_data['otp']

            success, error_msg = verify_otp(phone, otp)
            if not success:
                if request.headers.get('HX-Request'):
                    return JsonResponse({'error': error_msg}, status=400)
                form.add_error('otp', error_msg)
                return render(request, 'accounts/otp_verify.html', {'form': form, 'phone': phone})

            # Get or create user
            user, created = User.objects.get_or_create(
                phone=phone,
                defaults={
                    'username': phone,
                    'is_verified': True,
                }
            )

            if not user.is_verified:
                user.is_verified = True
                user.save(update_fields=['is_verified'])

            # Merge guest cart on login
            session_key = request.session.session_key
            login(request, user, backend='django.contrib.auth.backends.ModelBackend')
            if session_key:
                merge_guest_cart(session_key, user)

            if created or not user.first_name:
                # New user: go to profile completion
                return redirect('accounts:complete_profile')

            next_url = request.GET.get('next', '/')
            messages.success(request, _('Welcome back, %(name)s!') % {'name': user.display_name})
            return redirect(next_url)
    else:
        phone = request.session.get('otp_phone', '')
        form = OTPVerifyForm(initial={'phone': phone})

    return render(request, 'accounts/otp_verify.html', {'form': form})


@login_required
def complete_profile_view(request):
    """Complete profile after first OTP login."""
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            user = form.save()
            # Handle referral
            ref_code = form.cleaned_data.get('referral_code', '')
            if ref_code:
                try:
                    referrer = User.objects.get(referral_code=ref_code)
                    if referrer != user:
                        user.referred_by = referrer
                        user.save(update_fields=['referred_by'])
                except User.DoesNotExist:
                    pass
            messages.success(request, _('Profile saved!'))
            return redirect('/')
    else:
        form = UserRegistrationForm(instance=request.user)
    return render(request, 'accounts/complete_profile.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, _('You have been logged out.'))
    return redirect('/')


@login_required
def account_dashboard(request):
    recent_orders = request.user.orders.select_related().prefetch_related('items')[:5]
    return render(request, 'accounts/dashboard.html', {
        'recent_orders': recent_orders,
        'wishlist_count': request.user.wishlist_items.count(),
        'address_count': request.user.addresses.count(),
    })


@login_required
def profile_view(request):
    if request.method == 'POST':
        form = ProfileUpdateForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            if request.headers.get('HX-Request'):
                return render(request, 'accounts/partials/profile_success.html')
            messages.success(request, _('Profile updated successfully.'))
            return redirect('accounts:profile')
    else:
        form = ProfileUpdateForm(instance=request.user)
    return render(request, 'accounts/profile.html', {'form': form})


@login_required
def phone_change_request_view(request):
    """GET: phone-input form. POST: validate, send OTP, return OTP partial."""
    if request.method == 'GET':
        form = PhoneChangeForm(current_phone=request.user.phone)
        return render(request, 'accounts/partials/phone_change_form.html', {'phone_form': form})

    form = PhoneChangeForm(request.POST, current_phone=request.user.phone)
    if not form.is_valid():
        return render(request, 'accounts/partials/phone_change_form.html', {'phone_form': form})

    new_phone = form.cleaned_data['phone']
    otp, created = generate_otp(new_phone)

    if not created:
        cooldown = get_resend_cooldown(new_phone)
        form.add_error('phone', f'Please wait {cooldown}s before requesting another OTP.')
        return render(request, 'accounts/partials/phone_change_form.html', {'phone_form': form})

    if not send_otp(new_phone, otp):
        form.add_error(None, 'Failed to send OTP. Please try again.')
        return render(request, 'accounts/partials/phone_change_form.html', {'phone_form': form})

    request.session['pending_phone_change'] = new_phone
    return render(request, 'accounts/partials/phone_change_otp.html', {'new_phone': new_phone})


@login_required
@ratelimit(key='user', rate='10/h', method='POST', block=True)
def phone_change_verify_view(request):
    """POST: verify OTP and save new phone number."""
    new_phone = request.session.get('pending_phone_change')
    if not new_phone:
        return render(request, 'accounts/partials/phone_change_form.html', {
            'phone_form': PhoneChangeForm(current_phone=request.user.phone),
            'error': 'Session expired. Please start again.',
        })

    otp = request.POST.get('otp', '').strip()
    success, error_msg = verify_otp(new_phone, otp)

    if not success:
        return render(request, 'accounts/partials/phone_change_otp.html', {
            'new_phone': new_phone,
            'error': error_msg,
        })

    # Update phone (and username if it matches old phone)
    old_phone = request.user.phone
    request.user.phone = new_phone
    request.user.is_verified = True
    if request.user.username == old_phone:
        request.user.username = new_phone
    request.user.save(update_fields=['phone', 'username', 'is_verified'])

    request.session.pop('pending_phone_change', None)
    return render(request, 'accounts/partials/phone_change_success.html', {'new_phone': new_phone})


@login_required
def address_list(request):
    addresses = request.user.addresses.all()
    return render(request, 'accounts/addresses.html', {
        'addresses': addresses,
        'add_form': AddressForm(),
    })


@login_required
def address_add(request):
    if request.method == 'POST':
        form = AddressForm(request.POST)
        if form.is_valid():
            address = form.save(commit=False)
            address.user = request.user
            address.save()
            if request.headers.get('HX-Request'):
                return render(request, 'accounts/partials/address_card.html', {'address': address})
            messages.success(request, _('Address added.'))
            return redirect('accounts:addresses')
    else:
        form = AddressForm()
    return render(request, 'accounts/address_form.html', {'form': form, 'title': _('Add Address')})


@login_required
def address_edit(request, pk):
    address = get_object_or_404(Address, pk=pk, user=request.user)
    if request.method == 'POST':
        form = AddressForm(request.POST, instance=address)
        if form.is_valid():
            form.save()
            if request.headers.get('HX-Request'):
                return render(request, 'accounts/partials/address_card.html', {'address': address})
            messages.success(request, _('Address updated.'))
            return redirect('accounts:addresses')
    else:
        form = AddressForm(instance=address)
    return render(request, 'accounts/address_form.html', {'form': form, 'title': _('Edit Address'), 'address': address})


@login_required
@require_POST
def address_delete(request, pk):
    address = get_object_or_404(Address, pk=pk, user=request.user)
    address.delete()
    if request.headers.get('HX-Request'):
        return HttpResponse('')
    messages.success(request, _('Address deleted.'))
    return redirect('accounts:addresses')


@login_required
@require_POST
def address_set_default(request, pk):
    address = get_object_or_404(Address, pk=pk, user=request.user)
    address.is_default = True
    address.save()
    if request.headers.get('HX-Request'):
        addresses = request.user.addresses.all()
        return render(request, 'accounts/partials/address_list.html', {'addresses': addresses})
    return redirect('accounts:addresses')
