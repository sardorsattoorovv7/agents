from __future__ import annotations

from django.db.models import Sum, Count
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from .models import (
    User, Role, ManagerAgent,
    Region, District, AgentTerritory, AgentMonthlyPlan,
    Product, Competitor, CompetitorSurvey, CompetitorPrice,
    RegionPricePolicy, Lead, Customer, Order, OrderItem,
    Payment, Debt, Collateral, Note, Attachment, AuditLog,
)
from .serializers import (
    UserSerializer, RoleSerializer, ManagerAgentSerializer,
    RegionSerializer, DistrictSerializer, AgentTerritorySerializer, AgentMonthlyPlanSerializer,
    ProductSerializer, CompetitorSerializer, CompetitorSurveySerializer, CompetitorPriceSerializer,
    RegionPricePolicySerializer, LeadSerializer, CustomerSerializer, OrderSerializer, OrderItemSerializer,
    PaymentSerializer, DebtSerializer, CollateralSerializer, NoteSerializer, AttachmentSerializer, AuditLogSerializer,
)
from .permissions import (
    IsGDOrAnalyst, IsManagerOrAbove, IsAgentOrAbove,
    filter_customers, filter_leads, filter_orders, filter_surveys,
    is_gd, is_manager, is_analyst,
)


class BaseViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        # auto-set created_by fields where present
        fields = serializer.fields
        kwargs = {}
        if 'created_by' in fields and 'created_by' not in serializer.validated_data:
            kwargs['created_by'] = self.request.user
        if 'uploaded_by' in fields and 'uploaded_by' not in serializer.validated_data:
            kwargs['uploaded_by'] = self.request.user
        return serializer.save(**kwargs)


# ----------------------------
# Auth / Users
# ----------------------------

class RoleViewSet(BaseViewSet):
    queryset = Role.objects.all().order_by('id')
    serializer_class = RoleSerializer
    permission_classes = [IsGDOrAnalyst]


class UserViewSet(BaseViewSet):
    queryset = User.objects.all().prefetch_related('roles').order_by('id')
    serializer_class = UserSerializer
    permission_classes = [IsManagerOrAbove]

    @action(detail=True, methods=['post'], permission_classes=[IsManagerOrAbove])
    def set_roles(self, request, pk=None):
        user = self.get_object()
        role_names = request.data.get('roles', [])
        roles = Role.objects.filter(name__in=role_names)
        user.roles.set(roles)
        return Response({'ok': True, 'roles': [r.name for r in user.roles.all()]})


class ManagerAgentViewSet(BaseViewSet):
    queryset = ManagerAgent.objects.select_related('manager', 'agent').all()
    serializer_class = ManagerAgentSerializer
    permission_classes = [IsManagerOrAbove]


# ----------------------------
# Geography / assignment
# ----------------------------

class RegionViewSet(BaseViewSet):
    queryset = Region.objects.all().order_by('name')
    serializer_class = RegionSerializer
    permission_classes = [IsAgentOrAbove]


class DistrictViewSet(BaseViewSet):
    queryset = District.objects.select_related('region').all().order_by('name')
    serializer_class = DistrictSerializer
    permission_classes = [IsAgentOrAbove]


class AgentTerritoryViewSet(BaseViewSet):
    queryset = AgentTerritory.objects.select_related('agent', 'region', 'district', 'assigned_by').all()
    serializer_class = AgentTerritorySerializer
    permission_classes = [IsManagerOrAbove]


class AgentMonthlyPlanViewSet(BaseViewSet):
    queryset = AgentMonthlyPlan.objects.select_related('agent', 'region', 'created_by').all()
    serializer_class = AgentMonthlyPlanSerializer
    permission_classes = [IsManagerOrAbove]

    @action(detail=False, methods=['get'], permission_classes=[IsAgentOrAbove])
    def my_progress(self, request):
        """Agent o'z planini va bajarilishini ko'radi."""
        user = request.user
        month = request.query_params.get('month')  # YYYY-MM
        qs = AgentMonthlyPlan.objects.filter(agent=user)
        if month:
            qs = qs.filter(month=month)
        plan = qs.order_by('-month').first()
        if not plan:
            return Response({'detail': 'No plan found'}, status=status.HTTP_404_NOT_FOUND)

        # Calculate actuals
        orders_qs = Order.objects.filter(agent=user, created_at__year=plan.month_year, created_at__month=plan.month_month)
        sales = orders_qs.aggregate(s=Sum('final_amount'))['s'] or 0
        new_customers = Customer.objects.filter(owner_agent=user, created_at__year=plan.month_year, created_at__month=plan.month_month).count()
        order_count = orders_qs.count()
        collections = Payment.objects.filter(order__agent=user, created_at__year=plan.month_year, created_at__month=plan.month_month).aggregate(s=Sum('amount'))['s'] or 0

        def pct(actual, target):
            if not target:
                return None
            return float((Decimal(actual) / Decimal(target)) * Decimal('100'))

        data = AgentMonthlyPlanSerializer(plan).data
        data['actual_sales_amount'] = float(sales)
        data['actual_new_customers'] = int(new_customers)
        data['actual_orders'] = int(order_count)
        data['actual_collections_amount'] = float(collections)
        data['pct_sales'] = pct(sales, plan.target_sales_amount)
        data['pct_new_customers'] = pct(new_customers, plan.target_new_customers)
        data['pct_orders'] = pct(order_count, plan.target_orders)
        data['pct_collections'] = pct(collections, plan.target_collections_amount)

        return Response(data)


# ----------------------------
# Catalog / competitors / pricing
# ----------------------------

class ProductViewSet(BaseViewSet):
    queryset = Product.objects.all().order_by('name')
    serializer_class = ProductSerializer
    permission_classes = [IsManagerOrAbove]


class CompetitorViewSet(BaseViewSet):
    queryset = Competitor.objects.select_related('region', 'district').all().order_by('name')
    serializer_class = CompetitorSerializer
    permission_classes = [IsAgentOrAbove]


class CompetitorSurveyViewSet(BaseViewSet):
    serializer_class = CompetitorSurveySerializer
    permission_classes = [IsAgentOrAbove]

    def get_queryset(self):
        qs = CompetitorSurvey.objects.select_related('competitor', 'agent', 'region', 'district').all().order_by('-visit_date')
        return filter_surveys(qs, self.request.user)

    def perform_create(self, serializer):
        serializer.save(agent=self.request.user)


class CompetitorPriceViewSet(BaseViewSet):
    queryset = CompetitorPrice.objects.select_related('survey', 'product').all()
    serializer_class = CompetitorPriceSerializer
    permission_classes = [IsAgentOrAbove]


class RegionPricePolicyViewSet(BaseViewSet):
    queryset = RegionPricePolicy.objects.select_related('region', 'product', 'created_by').all().order_by('-effective_from')
    serializer_class = RegionPricePolicySerializer
    permission_classes = [IsManagerOrAbove]


# ----------------------------
# Leads / customers
# ----------------------------

class LeadViewSet(BaseViewSet):
    serializer_class = LeadSerializer
    permission_classes = [IsAgentOrAbove]

    def get_queryset(self):
        qs = Lead.objects.select_related('agent', 'region', 'district').all().order_by('-created_at')
        return filter_leads(qs, self.request.user)

    def perform_create(self, serializer):
        serializer.save(agent=self.request.user)


class CustomerViewSet(BaseViewSet):
    serializer_class = CustomerSerializer
    permission_classes = [IsAgentOrAbove]

    def get_queryset(self):
        qs = Customer.objects.select_related('owner_agent', 'region', 'district', 'lead').all().order_by('-created_at')
        return filter_customers(qs, self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner_agent=self.request.user)

    @action(detail=True, methods=['post'], permission_classes=[IsAgentOrAbove])
    def convert_lead(self, request, pk=None):
        customer = self.get_object()
        if not customer.lead_id:
            return Response({'detail': 'Customer has no lead link'}, status=400)
        lead = customer.lead
        lead.status = Lead.Status.WON
        lead.save(update_fields=['status'])
        return Response({'ok': True, 'lead_status': lead.status})


# ----------------------------
# Orders / finance
# ----------------------------

class OrderViewSet(BaseViewSet):
    serializer_class = OrderSerializer
    permission_classes = [IsAgentOrAbove]

    def get_queryset(self):
        qs = Order.objects.select_related('customer', 'agent').prefetch_related('items').all().order_by('-created_at')
        return filter_orders(qs, self.request.user)

    def perform_create(self, serializer):
        serializer.save(agent=self.request.user)

    @action(detail=True, methods=['post'], permission_classes=[IsAgentOrAbove])
    def add_item(self, request, pk=None):
        order = self.get_object()
        ser = OrderItemSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        ser.save(order=order)
        order.recalculate_totals(save=True)
        return Response(OrderSerializer(order).data)


class PaymentViewSet(BaseViewSet):
    queryset = Payment.objects.select_related('order', 'created_by').all().order_by('-paid_date')
    serializer_class = PaymentSerializer
    permission_classes = [IsAgentOrAbove]

    def get_queryset(self):
        qs = super().get_queryset()
        return filter_orders(qs, self.request.user)


class DebtViewSet(BaseViewSet):
    queryset = Debt.objects.select_related('customer', 'order').all().order_by('-created_at')
    serializer_class = DebtSerializer
    permission_classes = [IsAgentOrAbove]

    def get_queryset(self):
        qs = super().get_queryset()
        # debts are customer-scoped
        user = self.request.user
        if is_gd(user) or is_analyst(user):
            return qs
        if is_manager(user):
            return qs.filter(customer__owner_agent_id__in=list(user.managed_agents.values_list('agent_id', flat=True)))
        return qs.filter(customer__owner_agent=user)


class CollateralViewSet(BaseViewSet):
    queryset = Collateral.objects.select_related('debt', 'created_by').all().order_by('-received_date')
    serializer_class = CollateralSerializer
    permission_classes = [IsAgentOrAbove]


class NoteViewSet(BaseViewSet):
    queryset = Note.objects.select_related('customer', 'order', 'created_by').all().order_by('-created_at')
    serializer_class = NoteSerializer
    permission_classes = [IsAgentOrAbove]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if is_gd(user) or is_analyst(user):
            return qs
        if is_manager(user):
            return qs.filter(created_by__in=list(user.managed_agents.values_list('agent_id', flat=True)) + [user.id])
        # Agent: private notes only for self
        return qs.filter(created_by=user)


class AttachmentViewSet(BaseViewSet):
    queryset = Attachment.objects.select_related('uploaded_by').all().order_by('-uploaded_at')
    serializer_class = AttachmentSerializer
    permission_classes = [IsAgentOrAbove]


class AuditLogViewSet(BaseViewSet):
    queryset = AuditLog.objects.select_related('actor').all().order_by('-created_at')
    serializer_class = AuditLogSerializer
    permission_classes = [IsGDOrAnalyst]


class DashboardViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated]

    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def summary(self, request):
        """Quick KPI summary (director/analyst sees all; manager sees own agents; agent sees self)."""
        user = request.user
        orders = Order.objects.all()
        customers = Customer.objects.all()
        leads = Lead.objects.all()
        payments = Payment.objects.all()
        if not (is_gd(user) or is_analyst(user)):
            if is_manager(user):
                agent_ids = list(user.managed_agents.values_list('agent_id', flat=True))
                orders = orders.filter(agent_id__in=agent_ids)
                customers = customers.filter(owner_agent_id__in=agent_ids)
                leads = leads.filter(agent_id__in=agent_ids)
                payments = payments.filter(order__agent_id__in=agent_ids)
            else:
                orders = orders.filter(agent=user)
                customers = customers.filter(owner_agent=user)
                leads = leads.filter(agent=user)
                payments = payments.filter(order__agent=user)

        total_sales = orders.aggregate(s=Sum('final_amount'))['s'] or 0
        total_payments = payments.aggregate(s=Sum('amount'))['s'] or 0
        overdue_debts = Debt.objects.filter(status=Debt.Status.OVERDUE)
        if not (is_gd(user) or is_analyst(user)):
            if is_manager(user):
                agent_ids = list(user.managed_agents.values_list('agent_id', flat=True))
                overdue_debts = overdue_debts.filter(customer__owner_agent_id__in=agent_ids)
            else:
                overdue_debts = overdue_debts.filter(customer__owner_agent=user)

        return Response({
            'orders': orders.count(),
            'customers': customers.count(),
            'leads': leads.count(),
            'total_sales': float(total_sales),
            'total_collections': float(total_payments),
            'overdue_debts': overdue_debts.count(),
        })
