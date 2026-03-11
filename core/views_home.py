from django.shortcuts import redirect
from django.contrib.auth.decorators import login_required
from core.models import UserRole  # sizdagi nomga moslang

def get_role(user):
    ur = UserRole.objects.filter(user=user).select_related("role").first()
    return ur.role.name if ur else None  # "GD" / "MANAGER" / "ANALYST" / "AGENT"

@login_required
def home_router(request):
    role = get_role(request.user)

    if role == "GD":
        return redirect("gd_dashboard")
    if role == "MANAGER":
        return redirect("manager_dashboard")
    if role == "ANALYST":
        return redirect("analyst_dashboard")
    if role == "AGENT":
        return redirect("agent_dashboard")

    # rol yo'q bo'lsa admin yoki xabar sahifasiga
    return redirect("/admin/")
