"""Notifications views."""
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST


@login_required
def notification_list(request):
    notifications = request.user.notifications.all()[:50]
    return render(request, 'accounts/notifications.html', {'notifications': notifications})


@login_required
@require_POST
def mark_read(request, pk):
    request.user.notifications.filter(pk=pk).update(is_read=True)
    if request.headers.get('HX-Request'):
        return JsonResponse({'ok': True})
    from django.shortcuts import redirect
    return redirect('notifications:list')


@login_required
@require_POST
def mark_all_read(request):
    request.user.notifications.filter(is_read=False).update(is_read=True)
    return JsonResponse({'ok': True})
