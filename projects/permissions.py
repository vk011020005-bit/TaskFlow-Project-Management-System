from functools import wraps
from django.contrib import messages
from django.shortcuts import redirect


def role_required(*allowed_roles):
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            user = request.user

            if (
                user.is_superuser
                or getattr(user, 'role', None) in allowed_roles
            ):
                return view_func(request, *args, **kwargs)

            messages.error(
                request,
                'You do not have permission to access this page.'
            )
            return redirect('dashboard')

        return wrapper
    return decorator
