from django import forms
from django.contrib.auth import get_user_model
from django.db import transaction
from decimal import Decimal

from core.models import (
    UserRole, 
    AgentProfile, 
    Role, 
    Order, 
    Customer, 
    District, 
    Region
)

User = get_user_model()

# -----------------------------------------------------------
# 1. AGENT YARATISH FORMASI
# -----------------------------------------------------------
class AgentCreateForm(forms.Form):
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'input'}))
    name = forms.CharField(max_length=255, widget=forms.TextInput(attrs={'class': 'input'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'input'}))

    owner_id = forms.ModelChoiceField(
        queryset=User.objects.none(),
        required=False,
        label="Qaysi managerga biriktirilsin?",
        widget=forms.Select(attrs={'class': 'input'})
    )

    def __init__(self, *args, request_user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.request_user = request_user

        role_code = None
        if request_user and hasattr(request_user, "userrole") and request_user.userrole and request_user.userrole.role:
            role_code = getattr(request_user.userrole.role, "name", None)

        if role_code == "GD":
            managers = User.objects.filter(userrole__role__name="MANAGER")
            self.fields["owner_id"].queryset = managers
        else:
            self.fields.pop("owner_id", None)

    @transaction.atomic
    def save(self):
        email = self.cleaned_data["email"].lower().strip()
        name = self.cleaned_data["name"].strip()
        password = self.cleaned_data["password"]

        user = User.objects.create_user(email=email, password=password, full_name=name)

        agent_role, _ = Role.objects.get_or_create(name="AGENT", defaults={"description": "Agent role"})
        UserRole.objects.update_or_create(user=user, defaults={"role": agent_role})

        owner = self.request_user
        req_role_code = None
        if self.request_user and hasattr(self.request_user, "userrole") and self.request_user.userrole and self.request_user.userrole.role:
            req_role_code = getattr(self.request_user.userrole.role, "name", None)

        if req_role_code == "GD":
            chosen = self.cleaned_data.get("owner_id")
            owner = chosen or self.request_user

        AgentProfile.objects.create(user=user, owner=owner)
        return user

# -----------------------------------------------------------
# 2. MIJOZ YARATISH FORMASI (FieldError tuzatilgan qism)
# -----------------------------------------------------------
class CustomerCreateForm(forms.ModelForm):
    class Meta:
        model = Customer
        # 'name' maydoni olib tashlandi, modelga mos maydonlar qo'shildi
        fields = ["first_name", "last_name", "phone", "region", "district", "address", "capital"]
        
        widgets = {
            "first_name": forms.TextInput(attrs={"class": "input", "placeholder": "Mijoz ismi"}),
            "last_name": forms.TextInput(attrs={"class": "input", "placeholder": "Mijoz familyasi"}),
            "phone": forms.TextInput(attrs={"class": "input", "placeholder": "+998..."}),
            "region": forms.Select(attrs={"class": "input", "id": "id_region"}),
            "district": forms.Select(attrs={"class": "input", "id": "id_district"}),
            "address": forms.TextInput(attrs={"class": "input", "placeholder": "Aniq manzil"}),
            "capital": forms.NumberInput(attrs={"class": "input", "placeholder": "Kapitali", "step": "0.01"}),
        }

# -----------------------------------------------------------
# 3. BUYURTMA YARATISH FORMASI
# -----------------------------------------------------------
class AgentOrderCreateForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ["customer", "square", "final_amount"]
        widgets = {
            "customer": forms.Select(attrs={"class": "input"}),
            "square": forms.NumberInput(attrs={"placeholder": "Kvadrat (m²)", "class": "input", "step": "0.01", "min": "0"}),
            "final_amount": forms.NumberInput(attrs={"placeholder": "Jami summa", "class": "input", "step": "0.01", "min": "0"}),
        }

    def __init__(self, *args, agent_user=None, **kwargs):
        super().__init__(*args, **kwargs)
        qs = Customer.objects.all()
        if agent_user:
            qs = qs.filter(owner_agent=agent_user)

        self.fields["customer"].queryset = qs
        
        # Customer labelini yangi maydonlarga moslash
        self.fields["customer"].label_from_instance = lambda c: f"{c.first_name} {c.last_name} — {c.phone}"