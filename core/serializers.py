from __future__ import annotations

from django.contrib.auth import authenticate
from rest_framework import serializers

from .models import (
    User,
    Role,
    ManagerAgent,
    Region,
    District,
    AgentTerritory,
    AgentMonthlyPlan,
    Product,
    Competitor,
    CompetitorSurvey,
    CompetitorPrice,
    RegionPricePolicy,
    Lead,
    Customer,
    Order,
    OrderItem,
    Payment,
    Debt,
    Collateral,
    Note,
    Attachment,
    AuditLog,
)


class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = ['id', 'name', 'description']


class UserSerializer(serializers.ModelSerializer):
    roles = RoleSerializer(many=True, read_only=True)

    class Meta:
        model = User
        fields = ['id', 'email', 'full_name', 'phone', 'is_active', 'created_at', 'roles']


class UserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    roles = serializers.ListField(child=serializers.CharField(), write_only=True, required=False)

    class Meta:
        model = User
        fields = ['id', 'email', 'full_name', 'phone', 'password', 'roles']

    def create(self, validated_data):
        role_names = validated_data.pop('roles', [])
        password = validated_data.pop('password')
        user = User.objects.create_user(password=password, **validated_data)
        if role_names:
            roles = Role.objects.filter(name__in=role_names)
            user.roles.set(roles)
        return user


class RegionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Region
        fields = ['id', 'name']


class DistrictSerializer(serializers.ModelSerializer):
    class Meta:
        model = District
        fields = ['id', 'region', 'name']


class ManagerAgentSerializer(serializers.ModelSerializer):
    class Meta:
        model = ManagerAgent
        fields = ['id', 'manager', 'agent', 'is_active', 'created_at']


class AgentTerritorySerializer(serializers.ModelSerializer):
    class Meta:
        model = AgentTerritory
        fields = ['id', 'agent', 'region', 'district', 'start_date', 'end_date', 'is_active', 'assigned_by']


class AgentMonthlyPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgentMonthlyPlan
        fields = [
            'id', 'agent', 'region', 'month',
            'target_sales_amount', 'target_new_customers', 'target_orders', 'target_collections_amount',
            'created_at', 'created_by'
        ]


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ['id', 'name', 'category', 'unit', 'is_active']


class CompetitorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Competitor
        fields = ['id', 'name', 'phone', 'address', 'region', 'district', 'geo_lat', 'geo_lng', 'is_active']


class CompetitorPriceSerializer(serializers.ModelSerializer):
    class Meta:
        model = CompetitorPrice
        fields = ['id', 'survey', 'product', 'price', 'currency', 'payment_terms', 'delivery_terms']


class CompetitorSurveySerializer(serializers.ModelSerializer):
    prices = CompetitorPriceSerializer(many=True, read_only=True, source='competitorprice_set')

    class Meta:
        model = CompetitorSurvey
        fields = ['id', 'competitor', 'agent', 'region', 'district', 'visit_date', 'notes', 'confidence', 'created_at', 'prices']


class RegionPricePolicySerializer(serializers.ModelSerializer):
    class Meta:
        model = RegionPricePolicy
        fields = [
            'id', 'region', 'product', 'recommended_price', 'min_price', 'max_price',
            'rationale', 'effective_from', 'effective_to', 'created_by', 'created_at'
        ]


class LeadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lead
        fields = ['id', 'agent', 'region', 'district', 'name', 'phone', 'source', 'status', 'notes', 'created_at']


class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ['id', 'owner_agent', 'region', 'district', 'name', 'phone', 'address', 'segment', 'lead', 'created_at']


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ['id', 'order', 'product', 'qty', 'unit_price', 'line_total']


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True, source='items')

    class Meta:
        model = Order
        fields = [
            'id', 'customer', 'agent', 'order_number', 'order_date', 'deadline', 'status',
            'total_amount', 'discount_amount', 'final_amount', 'comment', 'created_at', 'items'
        ]


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = ['id', 'order', 'amount', 'currency', 'method', 'paid_date', 'receipt_no', 'created_by', 'created_at']


class DebtSerializer(serializers.ModelSerializer):
    class Meta:
        model = Debt
        fields = ['id', 'customer', 'order', 'principal_amount', 'remaining_amount', 'due_date', 'status', 'created_at']


class CollateralSerializer(serializers.ModelSerializer):
    class Meta:
        model = Collateral
        fields = ['id', 'debt', 'type', 'description', 'estimated_value', 'status', 'received_date', 'released_date', 'created_by', 'created_at']


class NoteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Note
        fields = ['id', 'customer', 'order', 'created_by', 'text', 'created_at', 'is_private']


class AttachmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Attachment
        fields = ['id', 'uploaded_by', 'file', 'file_name', 'entity_type', 'entity_id', 'uploaded_at']


class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = ['id', 'actor', 'action', 'entity_type', 'entity_id', 'before_json', 'after_json', 'created_at', 'ip']
