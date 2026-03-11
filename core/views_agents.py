from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import redirect, render
from django.contrib import messages

from django.http import HttpResponseForbidden
from django.contrib.auth.decorators import login_required
from core.forms import AgentCreateForm
from core.models import AgentProfile

def _role(user):
    return getattr(getattr(user, "userrole", None), "role", "NO_ROLE")


@login_required
def agent_manage(request):
    role = (_role(request.user) or "").strip().upper()

    # ✅ superuser (va xohlasang staff) doim kiradi
    if request.user.is_superuser:
        role = "GD"

    if role not in ("GD", "MANAGER"):
        return HttpResponseForbidden("Bu sahifaga ruxsat yo‘q.")

    # list
    if role == "GD":
        agents_qs = AgentProfile.objects.select_related("user", "owner").order_by("-created_at")
    else:
        agents_qs = AgentProfile.objects.select_related("user", "owner").filter(owner=request.user).order_by("-created_at")

    if request.method == "POST":
        form = AgentCreateForm(request.POST, request_user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Agent muvaffaqiyatli qo‘shildi ✅")
            return redirect("agent_manage")
    else:
        form = AgentCreateForm(request_user=request.user)

    return render(request, "agents/manage.html", {
        "role": role,
        "form": form,
        "agents": agents_qs,
    })
