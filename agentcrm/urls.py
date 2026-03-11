from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views
from core import views_dashboard  # <--- Asosiy import shu

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("django.contrib.auth.urls")),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    
    # Dashboard va asosiy sahifa
    path("", views_dashboard.dashboard, name="dashboard"),
    path('dashboard/<int:pk>/', views_dashboard.dashboard, name='dashboard_with_pk'),

    # Mijozlar (MUHIM: views_dashboard ichidan olyapmiz)
    path('customers/', views_dashboard.customer_list, name='customer_list'),
    path('customers/<int:pk>/', views_dashboard.customer_detail, name='customer_detail'),
    path("customer/create/", views_dashboard.customer_create, name="customer_create"),
    path('ajax/load-districts/', views_dashboard.load_districts, name='ajax_load_districts'),
    
    # Agent amallari
    path("agent/orders/", views_dashboard.agent_orders, name="order_create"),
    path("agent/payments/", views_dashboard.agent_payments, name="payment_create"),
    path("agent/leads/", views_dashboard.agent_leads, name="lead_create"),
    path("agent/surveys/", views_dashboard.agent_surveys, name="survey_create"),
    # Mana bu qator borligiga va oxirida / belgisi borligiga ishonch hosil qiling
    path('agents/update-location/', views_dashboard.update_agent_location, name='update_location'),
        # Boshqa funksiyalar
    path('agents/api/locations/', views_dashboard.agent_location_api, name='agent_location_api'),
    path('add-travel/<int:agent_id>/', views_dashboard.add_travel, name='add_travel'),
    path('update-agent-region/', views_dashboard.update_agent_region, name='update_agent_region'),
    path('agents/map/', views_dashboard.agent_map, name='agent_realtime_map'),
    # Placeholderlar
    path("profile/", views_dashboard.dashboard, name="profile"),
    path("reports/", views_dashboard.dashboard, name="reports"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)