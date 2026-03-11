from __future__ import annotations

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()

router.register(r'users', views.UserViewSet, basename='user')
router.register(r'roles', views.RoleViewSet, basename='role')
router.register(r'manager-agents', views.ManagerAgentViewSet, basename='manager-agent')
router.register(r'regions', views.RegionViewSet, basename='region')
router.register(r'districts', views.DistrictViewSet, basename='district')
router.register(r'agent-territories', views.AgentTerritoryViewSet, basename='agent-territory')
router.register(r'plans', views.AgentMonthlyPlanViewSet, basename='plan')
router.register(r'products', views.ProductViewSet, basename='product')
router.register(r'competitors', views.CompetitorViewSet, basename='competitor')
router.register(r'surveys', views.CompetitorSurveyViewSet, basename='survey')
router.register(r'price-policies', views.RegionPricePolicyViewSet, basename='price-policy')
router.register(r'leads', views.LeadViewSet, basename='lead')
router.register(r'customers', views.CustomerViewSet, basename='customer')
router.register(r'orders', views.OrderViewSet, basename='order')
router.register(r'payments', views.PaymentViewSet, basename='payment')
router.register(r'debts', views.DebtViewSet, basename='debt')
router.register(r'collaterals', views.CollateralViewSet, basename='collateral')
router.register(r'notes', views.NoteViewSet, basename='note')
router.register(r'attachments', views.AttachmentViewSet, basename='attachment')
router.register(r'audit', views.AuditLogViewSet, basename='audit')
router.register(r'dashboard', views.DashboardViewSet, basename='dashboard')

urlpatterns = [
    path('', include(router.urls)),
]
