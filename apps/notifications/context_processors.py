def unread_notifications(request):
    """Inject unread notification count for account nav badge."""
    if request.user.is_authenticated:
        try:
            count = request.user.notifications.filter(is_read=False).count()
        except Exception:
            count = 0
    else:
        count = 0
    return {'unread_notifications_count': count}
