from __future__ import annotations

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import (
    User, Role, UserRole, ManagerAgent,
    Region, District, AgentTerritory, AgentMonthlyPlan,
    Product, Competitor, CompetitorSurvey, CompetitorPrice, RegionPricePolicy,
    Lead, Customer, Order, OrderItem, OrderStatusLog, Payment, Debt, Collateral,
    Note, Attachment, AuditLog,
)


class UserRoleInline(admin.TabularInline):
    model = UserRole
    extra = 1


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    ordering = ('email',)
    list_display = ('email', 'full_name', 'is_staff', 'is_active')
    search_fields = ('email', 'full_name', 'phone')
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal info', {'fields': ('full_name', 'phone')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login',)}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'full_name', 'phone', 'password1', 'password2', 'is_staff', 'is_active')
        }),
    )
    inlines = [UserRoleInline]


admin.site.register(Role)
admin.site.register(UserRole)
admin.site.register(ManagerAgent)

admin.site.register(Region)
admin.site.register(District)
admin.site.register(AgentTerritory)
admin.site.register(AgentMonthlyPlan)

admin.site.register(Product)
admin.site.register(Competitor)
admin.site.register(CompetitorSurvey)
admin.site.register(CompetitorPrice)
admin.site.register(RegionPricePolicy)

admin.site.register(Lead)
admin.site.register(Customer)
admin.site.register(Order)
admin.site.register(OrderItem)
admin.site.register(OrderStatusLog)
admin.site.register(Payment)
admin.site.register(Debt)
admin.site.register(Collateral)

admin.site.register(Note)
admin.site.register(Attachment)
admin.site.register(AuditLog)
