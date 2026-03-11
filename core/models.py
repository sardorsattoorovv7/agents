from __future__ import annotations

import uuid
from decimal import Decimal

from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.utils import timezone



def now():
    return timezone.now()


# ----------------------------
# Auth & RBAC
# ----------------------------

class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email: str, password: str | None, **extra_fields):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_user(self, email: str, password: str | None = None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email: str, password: str, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        return self._create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """Custom user: login by email. Phone/name for business usage."""

    id = models.BigAutoField(primary_key=True)
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=255)
    phone = models.CharField(max_length=32, blank=True)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    roles = models.ManyToManyField("Role", through="UserRole", related_name="users", blank=True)


    created_at = models.DateTimeField(default=now)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    def __str__(self) -> str:
        return f"{self.full_name} <{self.email}>"


class Role(models.Model):
    class Name(models.TextChoices):
        GD = "GD", "General Director"
        MANAGER = "MANAGER", "Head Manager"
        ANALYST = "ANALYST", "Analyst"
        AGENT = "AGENT", "Agent"

    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=32, choices=Name.choices, unique=True)
    description = models.CharField(max_length=255, blank=True)

    def __str__(self) -> str:
        return self.name


class UserRole(models.Model):
    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    role = models.ForeignKey(Role, on_delete=models.CASCADE)
    assigned_at = models.DateTimeField(default=now)

    class Meta:
        unique_together = ("user", "role")


class ManagerAgent(models.Model):
    """Which manager controls which agents."""

    id = models.BigAutoField(primary_key=True)
    manager = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="managed_agents")
    agent = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="agent_managers")
    created_at = models.DateTimeField(default=now)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ("manager", "agent")


# ----------------------------
# Geography
# ----------------------------

from django.db import models
from django.conf import settings

class Region(models.Model):
    name = models.CharField(max_length=120)

    def __str__(self):
        return self.name



# core/models.py
class District(models.Model):
    name = models.CharField(max_length=100)
    region = models.ForeignKey(Region, on_delete=models.CASCADE)
    latitude = models.FloatField(null=True, blank=True)  # Masalan: 41.31108
    longitude = models.FloatField(null=True, blank=True) # Masalan: 69.24056


class AgentTerritory(models.Model):
    id = models.BigAutoField(primary_key=True)
    agent = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="territories")
    region = models.ForeignKey(Region, on_delete=models.CASCADE)
    district = models.ForeignKey(District, on_delete=models.SET_NULL, null=True, blank=True)

    start_date = models.DateField(default=timezone.localdate)
    end_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    assigned_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="assigned_territories")

    def __str__(self) -> str:
        d = f"/{self.district.name}" if self.district else ""
        return f"{self.agent_id}: {self.region.name}{d}"


class AgentMonthlyPlan(models.Model):
    id = models.BigAutoField(primary_key=True)
    agent = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="plans")
    region = models.ForeignKey(Region, on_delete=models.SET_NULL, null=True, blank=True)
    month = models.CharField(max_length=7)  # YYYY-MM

    target_sales_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0"))
    target_new_customers = models.PositiveIntegerField(default=0)
    target_orders = models.PositiveIntegerField(default=0)
    target_collections_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0"))

    created_at = models.DateTimeField(default=now)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="created_plans")

    class Meta:
        unique_together = ("agent", "month", "region")


# ----------------------------
# Products, Competitors, Pricing
# ----------------------------

class Product(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=200)
    category = models.CharField(max_length=120, blank=True)
    unit = models.CharField(max_length=40, default="pcs")
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ("name", "category", "unit")

    def __str__(self) -> str:
        return self.name


class Competitor(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=200)
    phone = models.CharField(max_length=32, blank=True)
    address = models.CharField(max_length=255, blank=True)

    region = models.ForeignKey(Region, on_delete=models.CASCADE)
    district = models.ForeignKey(District, on_delete=models.SET_NULL, null=True, blank=True)

    geo_lat = models.CharField(max_length=40, blank=True)
    geo_lng = models.CharField(max_length=40, blank=True)

    is_active = models.BooleanField(default=True)

    def __str__(self) -> str:
        return self.name


class CompetitorSurvey(models.Model):
    id = models.BigAutoField(primary_key=True)
    competitor = models.ForeignKey(Competitor, on_delete=models.CASCADE, related_name="surveys")
    agent = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="competitor_surveys")

    region = models.ForeignKey(Region, on_delete=models.CASCADE)
    district = models.ForeignKey(District, on_delete=models.SET_NULL, null=True, blank=True)

    visit_date = models.DateField(default=timezone.localdate)
    notes = models.TextField(blank=True)
    confidence = models.PositiveSmallIntegerField(default=3)
    created_at = models.DateTimeField(default=now)


class CompetitorPrice(models.Model):
    id = models.BigAutoField(primary_key=True)
    survey = models.ForeignKey(CompetitorSurvey, on_delete=models.CASCADE, related_name="prices")
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    price = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=8, default="UZS")
    payment_terms = models.CharField(max_length=255, blank=True)
    delivery_terms = models.CharField(max_length=255, blank=True)

    class Meta:
        unique_together = ("survey", "product")


class RegionPricePolicy(models.Model):
    id = models.BigAutoField(primary_key=True)
    region = models.ForeignKey(Region, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)

    recommended_price = models.DecimalField(max_digits=14, decimal_places=2)
    min_price = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    max_price = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)

    rationale = models.TextField(blank=True)
    effective_from = models.DateField(default=timezone.localdate)
    effective_to = models.DateField(null=True, blank=True)

    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="created_price_policies")
    created_at = models.DateTimeField(default=now)

    class Meta:
        unique_together = ("region", "product", "effective_from")


# ----------------------------
# Leads, Customers
# ----------------------------

class Lead(models.Model):
    class Status(models.TextChoices):
        NEW = "NEW", "New"
        CONTACTED = "CONTACTED", "Contacted"
        NEGOTIATION = "NEGOTIATION", "Negotiation"
        WON = "WON", "Won"
        LOST = "LOST", "Lost"

    id = models.BigAutoField(primary_key=True)
    agent = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="leads")
    region = models.ForeignKey(Region, on_delete=models.CASCADE)
    district = models.ForeignKey(District, on_delete=models.SET_NULL, null=True, blank=True)

    name = models.CharField(max_length=200)
    phone = models.CharField(max_length=32)
    source = models.CharField(max_length=40, default="field")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NEW)
    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(default=now)

class Customer(models.Model):
    first_name = models.CharField(max_length=100, verbose_name="Ismi")
    last_name = models.CharField(max_length=100, verbose_name="Familyasi")
    phone = models.CharField(max_length=32, verbose_name="Telefon raqami")
    
    # PROTECT o'rniga SET_NULL qilamiz
    region = models.ForeignKey(
        Region, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        verbose_name="Viloyat"
    )
    district = models.ForeignKey(
        District, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        verbose_name="Tuman"
    )
    
    address = models.CharField(max_length=255, blank=True, verbose_name="Manzil")
    capital = models.DecimalField(max_digits=15, decimal_places=2, default=0, verbose_name="Mijoz kapitali")
    
    owner_agent = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name="customers"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.phone})"

class AgentTravel(models.Model):
    agent = models.ForeignKey('User', on_delete=models.CASCADE, related_name='travels')
    region = models.ForeignKey('Region', on_delete=models.SET_NULL, null=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Safariy to'lov")
    start_date = models.DateField()
    end_date = models.DateField()
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.agent.full_name} - {self.region.name}"

# ----------------------------
# Orders & Payments
# ----------------------------

class Order(models.Model):
    class Status(models.TextChoices):
        NEW = "NEW", "New"
        PROCESS = "PROCESS", "In process"
        READY = "READY", "Ready"
        DELIVERED = "DELIVERED", "Delivered"
        CLOSED = "CLOSED", "Closed"
        CANCELLED = "CANCELLED", "Cancelled"

    id = models.BigAutoField(primary_key=True)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="orders")
    agent = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="orders")

    order_number = models.CharField(max_length=40, unique=True, default="")
    order_date = models.DateField(default=timezone.localdate)
    deadline = models.DateField(null=True, blank=True)
    # core/models.py (Order ichida)
    square = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NEW)

    total_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0"))
    discount_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0"))
    final_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0"))

    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(default=now)

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = f"ORD-{timezone.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)


class OrderItem(models.Model):
    id = models.BigAutoField(primary_key=True)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE)

    qty = models.DecimalField(max_digits=14, decimal_places=3)
    unit_price = models.DecimalField(max_digits=14, decimal_places=2)
    line_total = models.DecimalField(max_digits=14, decimal_places=2)


class OrderStatusLog(models.Model):
    id = models.BigAutoField(primary_key=True)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="status_logs")
    from_status = models.CharField(max_length=20)
    to_status = models.CharField(max_length=20)
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    changed_at = models.DateTimeField(default=now)
    comment = models.CharField(max_length=255, blank=True)


class Payment(models.Model):
    class Method(models.TextChoices):
        CASH = "cash", "Cash"
        CARD = "card", "Card"
        TRANSFER = "transfer", "Bank transfer"
        OTHER = "other", "Other"

    id = models.BigAutoField(primary_key=True)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="payments")

    amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=8, default="UZS")
    method = models.CharField(max_length=20, choices=Method.choices, default=Method.CASH)

    paid_date = models.DateField(default=timezone.localdate)
    receipt_no = models.CharField(max_length=80, blank=True)

    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(default=now)


# ----------------------------
# Debts & Collateral
# ----------------------------

class Debt(models.Model):
    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        PARTIAL = "PARTIAL", "Partial"
        PAID = "PAID", "Paid"
        OVERDUE = "OVERDUE", "Overdue"

    id = models.BigAutoField(primary_key=True)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="debts")
    order = models.OneToOneField(Order, on_delete=models.SET_NULL, null=True, blank=True, related_name="debt")

    principal_amount = models.DecimalField(max_digits=14, decimal_places=2)
    remaining_amount = models.DecimalField(max_digits=14, decimal_places=2)
    due_date = models.DateField(null=True, blank=True)

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(default=now)


class Collateral(models.Model):
    class Type(models.TextChoices):
        PROPERTY = "property", "Property"
        CAR = "car", "Car"
        GUARANTOR = "guarantor", "Guarantor"
        DOCUMENT = "document", "Document"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        HELD = "HELD", "Held"
        RELEASED = "RELEASED", "Released"
        LOST = "LOST", "Lost"

    id = models.BigAutoField(primary_key=True)
    debt = models.ForeignKey(Debt, on_delete=models.CASCADE, related_name="collaterals")

    type = models.CharField(max_length=20, choices=Type.choices, default=Type.DOCUMENT)
    description = models.TextField()
    estimated_value = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.HELD)
    received_date = models.DateField(default=timezone.localdate)
    released_date = models.DateField(null=True, blank=True)

    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(default=now)


# ----------------------------
# Notes, Attachments, Audit
# ----------------------------

class Note(models.Model):
    id = models.BigAutoField(primary_key=True)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, null=True, blank=True, related_name="notes")
    order = models.ForeignKey(Order, on_delete=models.CASCADE, null=True, blank=True, related_name="notes")

    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    text = models.TextField()
    created_at = models.DateTimeField(default=now)
    is_private = models.BooleanField(default=True)


class Attachment(models.Model):
    """Generic file reference. Real file storage can be local/S3.

    entity_type + entity_id gives link to object.
    """

    class EntityType(models.TextChoices):
        CUSTOMER = "CUSTOMER", "Customer"
        ORDER = "ORDER", "Order"
        COLLATERAL = "COLLATERAL", "Collateral"
        SURVEY = "SURVEY", "Competitor Survey"

    id = models.BigAutoField(primary_key=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)

    file = models.FileField(upload_to="uploads/%Y/%m/%d/")
    file_name = models.CharField(max_length=255)

    entity_type = models.CharField(max_length=20, choices=EntityType.choices)
    entity_id = models.PositiveBigIntegerField()

    uploaded_at = models.DateTimeField(default=now)


class AuditLog(models.Model):
    class Action(models.TextChoices):
        CREATE = "CREATE", "Create"
        UPDATE = "UPDATE", "Update"
        DELETE = "DELETE", "Delete"
        LOGIN = "LOGIN", "Login"
        EXPORT = "EXPORT", "Export"

    id = models.BigAutoField(primary_key=True)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=20, choices=Action.choices)

    entity_type = models.CharField(max_length=50)
    entity_id = models.PositiveBigIntegerField(null=True, blank=True)

    before_json = models.JSONField(null=True, blank=True)
    after_json = models.JSONField(null=True, blank=True)

    created_at = models.DateTimeField(default=now)
    ip = models.GenericIPAddressField(null=True, blank=True)
from django.conf import settings
from django.db import models

class AgentProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="agent_profile"
    )
    attached_region = models.ForeignKey(
        'Region', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name="agent_profiles"
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="agents",
        help_text="Agentni kim boshqaradi (Manager/GD)"
    )
    
    # --- YANGI QO'SHILADIGAN MAYDONLAR ---
    last_lat = models.FloatField(null=True, blank=True, verbose_name="Oxirgi kenglik")
    last_lng = models.FloatField(null=True, blank=True, verbose_name="Oxirgi uzunlik")
    last_seen = models.DateTimeField(null=True, blank=True, verbose_name="Oxirgi faollik")
    # -------------------------------------

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Agent: {self.user.full_name} -> {self.attached_region}"