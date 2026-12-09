
from .models import TaskNotification


def notification_count(request):
    unread_count = 0

    if request.user.is_authenticated:
        unread_count = TaskNotification.objects.filter(
            recipient=request.user,
            is_read=False
        ).count()

    return {
        'global_unread_count': unread_count
    }
