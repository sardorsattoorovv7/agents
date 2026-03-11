from django.http import HttpResponseForbidden
from core.models import UserRole

def get_role(user):
    ur = UserRole.objects.filter(user=user).select_related("role").first()
    return ur.role.name if ur else None

def role_required(*allowed_roles):
    def decorator(view_func):
        def _wrapped(request, *args, **kwargs):
            role = get_role(request.user)
            if role not in allowed_roles:
                return HttpResponseForbidden("Forbidden: ruxsat yo'q")
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator
