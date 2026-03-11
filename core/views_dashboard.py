from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.http import HttpResponseForbidden
from django.db.models import Sum, Count
from django.utils import timezone

from core.models import (
    UserRole,
    ManagerAgent,   # sizda MANAGER_AGENT bo'lsa shuni moslang
    Lead, Customer, Order, Payment, Debt, CompetitorSurvey,
)

def get_role(user):
    ur = UserRole.objects.filter(user=user).select_related("role").first()
    return ur.role.name if ur else None  # "GD" "MANAGER" "ANALYST" "AGENT"

def month_range():
    today = timezone.localdate()
    start = today.replace(day=1)
    return start, today

from django.db.models import Sum, Count
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponseForbidden
from django.utils import timezone
from datetime import date
import calendar

# Modellarni o'z proyektigizga moslab import qiling
from core.models import (
    Order, Payment, Debt, Lead, Customer, 
    CompetitorSurvey, ManagerAgent, UserRole, 
    Region, User, AgentTravel
)

def month_range():
    """Joriy oyning boshi va oxirini qaytaradi"""
    today = date.today()
    first_day = today.replace(day=1)
    last_day = today.replace(day=calendar.monthrange(today.year, today.month)[1])
    return first_day, last_day

from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.db.models import Sum, Count
from django.utils import timezone
# Modellaringizni import qilishni unutmang
# from .models import UserRole, Order, Payment, Debt, Lead, CompetitorSurvey, ManagerAgent, District, Region
from datetime import datetime, timedelta, time  # Klasslarni to'g'ridan-to'g'ri import qilamiz
from django.shortcuts import render, get_object_or_404
from django.utils import timezone
# ... boshqa importlar
from django.db.models.functions import Coalesce
from django.db.models import Value # Ko'pincha Coalesce bilan birga ishlatiladi
from django.db.models import Subquery, OuterRef, Value, Sum, Count,F
# Faylning eng tepasiga qo'shing yoki mavjud importni yangilang:
# Mavjud importni mana shunga almashtiring:
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import (
    F, Subquery, OuterRef, Value, Sum, Count, 
    Case, When, DecimalField, IntegerField, CharField
)
from django.db.models.functions import Coalesce
from django.utils import timezone
# Modellaringizni import qilishni unutmang
from .models import AgentProfile, Region, Order, UserRole

from django.db.models import Count, Sum, Avg, Q, Subquery, OuterRef, Value, CharField, Case, When
from django.db.models.functions import Coalesce
from django.core.exceptions import PermissionDenied


@login_required
def dashboard(request, pk=None):
    # 1. Rolni aniqlash
    user_role_obj = UserRole.objects.filter(user=request.user).select_related("role").first()
    role = user_role_obj.role.name if user_role_obj else None

    if role is None:
        return HttpResponseForbidden("Rol berilmagan. Admin role biriktirsin.")
    if hasattr(request.user, 'agent_profile'):
        if not request.user.agent_profile.is_active:
            raise PermissionDenied("Profilingiz faol emas. Kirish taqiqlangan!")
    start, end = month_range()
    target_user = get_object_or_404(User, pk=pk) if pk else request.user
    district_id = request.GET.get('district')
    region_id = request.GET.get('region')

    # Boshlang'ich context
    ctx = {
        "role": role, 
        "user": request.user,
        "target_user": target_user,
        "current_time": timezone.now(),
        "selected_district": district_id,
        "selected_region": region_id,
        "all_regions": Region.objects.all(), # GD uchun kerak
    }

    # --- AGENT VILOYATI VA TUMANLARINI ANIQLASH ---
    agent_region = None
    from core.models import AgentProfile
    profile = AgentProfile.objects.filter(user=target_user).select_related('attached_region').first()

    if profile and profile.attached_region:
        agent_region = profile.attached_region
    
    if agent_region is None:
        last_travel = AgentTravel.objects.filter(agent=target_user).order_by("-created_at").first()
        if last_travel:
            agent_region = last_travel.region

    ctx["agent_region"] = agent_region
    
    # --- HAFTALIK SAVDO MA'LUMOTLARI (Chart uchun) ---
    # Oxirgi 7 kunlik savdo ma'lumotlari
    today = timezone.now().date()
    week_dates = [today - timedelta(days=i) for i in range(6, -1, -1)]
    week_sales_data = {}
    
    for i, date in enumerate(week_dates):
        day_start = timezone.make_aware(datetime.combine(date, time.min))
        day_end = timezone.make_aware(datetime.combine(date, time.max))
        
        if role == "AGENT" or (role == "GD" and pk):
            day_sales = Order.objects.filter(
                agent=target_user,
                order_date__range=[day_start, day_end]
            ).aggregate(total=Sum("final_amount"))["total"] or 0
        elif role == "GD" and not pk:
            day_sales = Order.objects.filter(
                order_date__range=[day_start, day_end]
            ).aggregate(total=Sum("final_amount"))["total"] or 0
        elif role == "MANAGER":
            agent_ids = list(ManagerAgent.objects.filter(manager=request.user, is_active=True).values_list("agent_id", flat=True))
            day_sales = Order.objects.filter(
                agent_id__in=agent_ids,
                order_date__range=[day_start, day_end]
            ).aggregate(total=Sum("final_amount"))["total"] or 0
        elif role == "ANALYST":
            day_sales = Order.objects.filter(
                order_date__range=[day_start, day_end]
            ).aggregate(total=Sum("final_amount"))["total"] or 0
        
        week_sales_data[i+1] = day_sales
    
    ctx["kpi_sales_data"] = week_sales_data
    
    # --- QARZ MIQDORI ---
    ctx["kpi_debt_amount"] = 0
    
    # --- ASOSIY LOGIKA ---
    
    # 1. AGENT yoki GD biron agentni ko'rayotgan bo'lsa
    if role == "AGENT" or (role == "GD" and pk):
        orders_qs = Order.objects.filter(agent=target_user)
        payments_qs = Payment.objects.filter(order__agent=target_user)
        debts_qs = Debt.objects.filter(customer__owner_agent=target_user)

        if district_id:
            orders_qs = orders_qs.filter(customer__district_id=district_id)
            payments_qs = payments_qs.filter(order__customer__district_id=district_id)
            debts_qs = debts_qs.filter(customer__district_id=district_id)

        # Tumanlar ma'lumotlarini yig'ish (koordinatali)
        sidebar_districts = []
        if agent_region:
          sidebar_districts = District.objects.filter(region=agent_region).select_related('region').annotate(
            customer_count=Count('customer', distinct=True),         # 'customers' emas 'customer'
            order_count=Count('customer__orders', distinct=True),    # 'customers__orders' emas 'customer__orders'
            agent_name=Coalesce(
                Subquery(
                    AgentProfile.objects.filter(
                        attached_region=OuterRef('region')
                    ).values('user__full_name')[:1]
                ),
                Value('Tayinlanmagan')
            )
        ).order_by('name')
        
        ctx["sidebar_districts"] = sidebar_districts
        
        # Qarz miqdori
        debt_amount = debts_qs.filter(status__in=["OPEN","PARTIAL","OVERDUE"]).aggregate(
            total=Sum("remaining_amount")
        )["total"] or 0
        
        ctx.update({
            "kpi_orders_month": orders_qs.filter(order_date__range=[start, end]).count(),
            "kpi_sales_month": orders_qs.filter(order_date__range=[start, end]).aggregate(s=Sum("final_amount"))["s"] or 0,
            "kpi_payments_month": payments_qs.filter(paid_date__range=[start, end]).aggregate(s=Sum("amount"))["s"] or 0,
            "kpi_open_debts": debts_qs.filter(status__in=["OPEN","PARTIAL","OVERDUE"]).count(),
            "kpi_debt_amount": debt_amount,
            "recent_orders": orders_qs.select_related('customer').order_by("-created_at")[:8],
            "all_agents": User.objects.filter(
                userrole__role__name="AGENT"
            ).select_related('agent_profile__attached_region').distinct().annotate(
                customer_count=Count('customers', distinct=True),
                region_name=F('agent_profile__attached_region__name')
            ),
            "orders_target": 1500  # Maqsad
        })

    # 2. GD (General Director) Asosiy sahifa
    elif role == "GD" and not pk:
        orders_qs = Order.objects.all()
        selected_district_obj = District.objects.filter(id=district_id).first() if district_id else None
        
        # Barcha agentlar (ko'proq ma'lumotlar bilan)
        all_agents = User.objects.filter(userrole__role__name="AGENT")\
            .select_related("agent_profile__attached_region")\
            .distinct()\
            .annotate(
                customer_count=Count('customers', distinct=True),
                monthly_sales=Sum(
                    Case(
                        When(orders__order_date__range=[start, end], then=F('orders__final_amount')),
                        default=0,
                        output_field=DecimalField()
                    )
                ),
                order_count=Count(
                    Case(
                        When(orders__order_date__range=[start, end], then=F('orders__id')),
                        default=None
                    )
                )
            )
        
                # Tumanlar (koordinatali va agentlar bilan)
       

        # 2. Keyin view ichidagi so'rov (209-qator atrofida)
        sidebar_districts = District.objects.select_related('region').annotate(
            customer_count=Count('customer', distinct=True),
            order_count=Count('customer__orders', distinct=True),
            agent_name=Coalesce(
                Subquery(
                    AgentProfile.objects.filter(
                        attached_region=OuterRef('region')
                    ).values('user__full_name')[:1]
                ),
                Value('Tayinlanmagan')
            ),
            agent_status=Coalesce(
                Subquery(
                    AgentProfile.objects.filter(
                        attached_region=OuterRef('region')
                    ).annotate(
                        status_text=Case(
                            When(user__is_active=True, then=Value('active')),
                            When(user__is_active=False, then=Value('inactive')),
                            default=Value('unknown'),
                            output_field=CharField(),
                        )
                    ).values('status_text')[:1]
                ),
                Value('unknown')
            )
        ).order_by('region__name', 'name')
        
        # Qarz miqdori
        debt_amount = Debt.objects.filter(status__in=["OPEN","PARTIAL","OVERDUE"]).aggregate(
            total=Sum("remaining_amount")
        )["total"] or 0
        
        ctx.update({
            "all_agents": all_agents,
            "selected_district_obj": selected_district_obj,
            "sidebar_districts": sidebar_districts,
            "kpi_orders_month": orders_qs.filter(order_date__range=[start, end]).count(),
            "kpi_sales_month": orders_qs.filter(order_date__range=[start, end]).aggregate(s=Sum("final_amount"))["s"] or 0,
            "kpi_payments_month": Payment.objects.filter(paid_date__range=[start, end]).aggregate(s=Sum("amount"))["s"] or 0,
            "kpi_open_debts": Debt.objects.filter(status__in=["OPEN","PARTIAL","OVERDUE"]).count(),
            "kpi_debt_amount": debt_amount,
            "top_agents": orders_qs.values("agent__id", "agent__full_name").annotate(
                total=Sum("final_amount"), 
                cnt=Count("id")
            ).order_by("-total")[:10],
            "orders_target": 10000  # Maqsad
        })

    # 3. MANAGER
    elif role == "MANAGER":
        agent_ids = list(ManagerAgent.objects.filter(manager=request.user, is_active=True).values_list("agent_id", flat=True))
        orders_qs = Order.objects.filter(agent_id__in=agent_ids)
        payments_qs = Payment.objects.filter(order__agent_id__in=agent_ids)
        debts_qs = Debt.objects.filter(customer__owner_agent_id__in=agent_ids)
        
        # Agentlar ma'lumotlari
        all_agents = User.objects.filter(id__in=agent_ids)\
            .select_related("agent_profile__attached_region")\
            .annotate(
                customer_count=Count('customers', distinct=True),
                monthly_sales=Sum(
                    Case(
                        When(orders__order_date__range=[start, end], then=F('orders__final_amount')),
                        default=0,
                        output_field=DecimalField()
                    )
                )
            )
        
        # Tumanlar (manager agentlarining viloyatlari bo'yicha)
        manager_regions = Region.objects.filter(
            agent_profiles__user_id__in=agent_ids
        ).distinct()
        
        sidebar_districts = District.objects.filter(region__in=manager_regions)\
            .select_related('region')\
            .annotate(
                customer_count=Count('customers', distinct=True),
                order_count=Count('customers__orders', distinct=True),
                agent_name=Coalesce(
                    Subquery(
                        AgentProfile.objects.filter(
                            attached_region=OuterRef('region')
                        ).values('user__full_name')[:1]
                    ),
                    Value('Tayinlanmagan')
                )
            ).order_by('name')
        
        # Qarz miqdori
        debt_amount = debts_qs.filter(status__in=["OPEN","PARTIAL","OVERDUE"]).aggregate(
            total=Sum("remaining_amount")
        )["total"] or 0
        
        ctx.update({
            "all_agents": all_agents,
            "sidebar_districts": sidebar_districts,
            "kpi_orders_month": orders_qs.filter(order_date__range=[start, end]).count(),
            "kpi_sales_month": orders_qs.filter(order_date__range=[start, end]).aggregate(s=Sum("final_amount"))["s"] or 0,
            "kpi_payments_month": payments_qs.filter(paid_date__range=[start, end]).aggregate(s=Sum("amount"))["s"] or 0,
            "kpi_open_debts": debts_qs.filter(status__in=["OPEN","PARTIAL","OVERDUE"]).count(),
            "kpi_debt_amount": debt_amount,
            "orders_target": 5000  # Maqsad
        })

    # 4. ANALYST
    elif role == "ANALYST":
        orders_qs = Order.objects.all()
        payments_qs = Payment.objects.all()
        debts_qs = Debt.objects.all()
        
        # Barcha agentlar
        all_agents = User.objects.filter(userrole__role__name="AGENT")\
            .select_related("agent_profile__attached_region")\
            .annotate(
                customer_count=Count('customers', distinct=True),
                monthly_sales=Sum(
                    Case(
                        When(orders__order_date__range=[start, end], then=F('orders__final_amount')),
                        default=0,
                        output_field=DecimalField()
                    )
                )
            )
        
        # Barcha tumanlar
        sidebar_districts = District.objects.select_related('region')\
            .annotate(
                customer_count=Count('customers', distinct=True),
                order_count=Count('customers__orders', distinct=True),
                agent_name=Coalesce(
                    Subquery(
                        AgentProfile.objects.filter(
                            attached_region=OuterRef('region')
                        ).values('user__full_name')[:1]
                    ),
                    Value('Tayinlanmagan')
                )
            ).order_by('region__name', 'name')
        
        # Qarz miqdori
        debt_amount = debts_qs.filter(status__in=["OPEN","PARTIAL","OVERDUE"]).aggregate(
            total=Sum("remaining_amount")
        )["total"] or 0
        
        ctx.update({
            "all_agents": all_agents,
            "sidebar_districts": sidebar_districts,
            "kpi_sales_month": orders_qs.filter(order_date__range=[start, end]).aggregate(s=Sum("final_amount"))["s"] or 0,
            "kpi_payments_month": payments_qs.filter(paid_date__range=[start, end]).aggregate(s=Sum("amount"))["s"] or 0,
            "kpi_open_debts": debts_qs.filter(status__in=["OPEN","PARTIAL","OVERDUE"]).count(),
            "kpi_debt_amount": debt_amount,
            "orders_target": 20000  # Maqsad
        })
    
    else:
        return HttpResponseForbidden(f"Sizda ({role}) sahifaga kirish huquqi yo'q.")

    return render(request, "dashboard.html", ctx)

# Safar qo'shish uchun funksiya (Modal uchun)
@login_required
def add_travel(request, agent_id):
    if request.method == "POST":
        agent = get_object_or_404(User, id=agent_id)
        region_id = request.POST.get("region")
        amount = request.POST.get("amount")
        start_date = request.POST.get("start_date")
        end_date = request.POST.get("end_date")
        
        AgentTravel.objects.create(
            agent=agent,
            region_id=region_id,
            amount=amount,
            start_date=start_date,
            end_date=end_date,
        )
    return redirect('dashboard')

from django.shortcuts import redirect
from django.contrib import messages
from django.contrib.auth import get_user_model
from .models import Region # Region modeli qayerda bo'lsa o'sha yerdan import qiling

User = get_user_model()
from django.db import transaction
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, get_object_or_404
from django.http import HttpResponseForbidden
from core.models import AgentProfile, UserRole

@login_required
@transaction.atomic  # Ma'lumotlar bazasi bilan ishlashda xatolik bo'lsa, ortga qaytaradi
def update_agent_region(request):
    # 1. Huquqni tekshirish: Faqat GD (yoki Admin) o'zgartira olsin
    user_role_obj = UserRole.objects.filter(user=request.user).select_related("role").first()
    role = user_role_obj.role.name if user_role_obj else None
    
    if role != "GD":
        return HttpResponseForbidden("Sizda agent viloyatini o'zgartirish huquqi yo'q!")

    if request.method == "POST":
        agent_id = request.POST.get("agent_id")
        region_id = request.POST.get("region_id")

        if not agent_id or not region_id:
            return redirect("dashboard")

        # 2. get_or_create o'rniga update_or_create ishlatish qulayroq
        # Bu metod profil bo'lsa yangilaydi, bo'lmasa yaratadi
        AgentProfile.objects.update_or_create(
            user_id=agent_id,
            defaults={
                'attached_region_id': region_id,
                # 'owner': request.user  # Agar profilingizda owner maydoni bo'lsa qoldiring
            }
        )
        
        # 3. Foydalanuvchi qayerdan kelgan bo'lsa o'sha sahifaga qaytarish (masalan, dashboard/4/ bo'lsa o'shaga)
        return redirect(request.META.get('HTTP_REFERER', 'dashboard'))

    return redirect("dashboard")
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.contrib import messages

from core.models import Customer
from core.forms import CustomerCreateForm

@login_required
def agent_customers(request):
    qs = Customer.objects.filter(owner_agent=request.user).order_by("-id")
    q = request.GET.get("q")
    if q:
        qs = qs.filter(full_name__icontains=q) | qs.filter(phone__icontains=q)
    return render(request, "agent/customers.html", {"customers": qs, "q": q or ""})

@login_required
def agent_customer_create(request):
    if request.method == "POST":
        form = CustomerCreateForm(request.POST)
        if form.is_valid():
            c = form.save(commit=False)
            c.owner_agent = request.user
            c.save()
            messages.success(request, "Mijoz qo‘shildi ✅")
            return redirect("agent_customers")
    else:
        form = CustomerCreateForm()
    return render(request, "agent/customer_create.html", {"form": form})


from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from core.forms import CustomerCreateForm

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from core.forms import CustomerCreateForm

@login_required
def customer_create(request):
    # Rolni aniqlash (Foydalanuvchi modelida 'role' maydoni bor deb hisoblaymiz)
    user_role = getattr(request.user, 'role', 'AGENT') 

    if request.method == "POST":
        form = CustomerCreateForm(request.POST)
        if form.is_valid():
            customer = form.save(commit=False)
            
            # Agar foydalanuvchi Agent bo'lsa, mijozni unga biriktiramiz
            if user_role == "AGENT":
                customer.owner_agent = request.user
            
            customer.save()
            return redirect("dashboard")
    else:
        form = CustomerCreateForm()

    return render(request, "customer/customer_form.html", {"form": form})



from django.shortcuts import render
from django.contrib.auth.decorators import login_required

from django.contrib import messages
from django.shortcuts import redirect
from django.utils import timezone

from core.forms import AgentOrderCreateForm

from core.models import Order

@login_required
def agent_orders(request):
    if request.method == "POST":
        form = AgentOrderCreateForm(request.POST, agent_user=request.user)
        if form.is_valid():
            o = form.save(commit=False)
            o.agent = request.user
            o.save()
            return redirect("order_create")
    else:
        form = AgentOrderCreateForm(agent_user=request.user)

    return render(request, "agents/orders.html", {"form": form})


@login_required
def agent_sales(request):
    return render(request, "agents/sales.html")

@login_required
def agent_payments(request):
    return render(request, "agents/payments.html")

@login_required
def agent_debts(request):
    return render(request, "agents/debts.html")

@login_required
def agent_leads(request):
    return render(request, "agents/leads.html")

@login_required
def agent_surveys(request):
    return render(request, "agents/surveys.html")




@login_required
def customer_create(request):
    # Rolni bazadagi UserRole modelidan aniqlaymiz
    ur = UserRole.objects.filter(user=request.user).select_related("role").first()
    role_name = ur.role.name if ur else "AGENT"

    if request.method == "POST":
        form = CustomerCreateForm(request.POST)
        if form.is_valid():
            customer = form.save(commit=False)
            
            # Agar AGENT bo'lsa, mijozni o'ziga biriktiradi
            if role_name == "AGENT":
                customer.owner_agent = request.user
            
            customer.save()
            messages.success(request, "Mijoz muvaffaqiyatli qo'shildi ✅")
            return redirect("dashboard")
    else:
        form = CustomerCreateForm()

    return render(request, "customer/customer_form.html", {"form": form})

from django.http import JsonResponse
from core.models import District

def load_districts(request):
    region_id = request.GET.get('region_id')
    districts = District.objects.filter(region_id=region_id).values('id', 'name')
    return JsonResponse(list(districts), safe=False)

from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from core.models import Customer, UserRole
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Customer

@login_required
def customer_list(request):
    user = request.user
    # Admin yoki GD ekanini tekshirish
    is_privileged = user.is_superuser or user.groups.filter(name__in=['ADMIN', 'GD']).exists()
    
    if is_privileged:
        customers = Customer.objects.all().select_related('owner_agent', 'region', 'district').order_by('-created_at')
    else:
        customers = Customer.objects.filter(owner_agent=user).select_related('region', 'district').order_by('-created_at')
    
    return render(request, 'customer/customer_list.html', {
        'customers': customers,
        'is_privileged': is_privileged
    })

@login_required
def customer_detail(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    return render(request, 'customer/customer_detail.html', {'customer': customer})


def agent_payments(request):
    # Bazadagi barcha to'lovlarni olamiz
    payments = Payment.objects.all().order_by('-paid_date')
    
    context = {
        'payments': payments
    }
    return render(request, "agents/payments.html", context)

def agent_map(request):
    # Foydalanuvchi rolini aniqlash
    user_role_obj = UserRole.objects.filter(user=request.user).select_related("role").first()
    current_role = user_role_obj.role.name if user_role_obj else None

    if current_role != "GD":
        return HttpResponseForbidden("Sizda ruxsat yo'q")

    active_agents = AgentProfile.objects.select_related('user').filter(
        last_lat__isnull=False, 
        last_lng__isnull=False
    )
    
    return render(request, "agents/realtime_map.html", {
        "agents": active_agents,
        "role": current_role  # BU MUHIM! base.html dagi JS ishlashi uchun
    })
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
import json
from django.utils import timezone
@csrf_exempt
def update_agent_location(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            lat = data.get('lat')
            lng = data.get('lng')

            if not request.user.is_authenticated:
                return JsonResponse({"status": "error", "message": "Tizimga kirmagansiz"}, status=403)

            # Profil borligini tekshirish
            profile = getattr(request.user, 'agent_profile', None)
            
            if profile:
                profile.last_lat = lat
                profile.last_lng = lng
                profile.last_seen = timezone.now()
                profile.save()
                return JsonResponse({"status": "ok", "message": "Joylashuv yangilandi"})
            else:
                # Agar GD bo'lsa, xato bermaslik uchun shunchaki xabar yuboramiz
                return JsonResponse({
                    "status": "ignored", 
                    "message": "Sizda AgentProfile yo'q"
                }, status=200)

        except Exception as e:
            return JsonResponse({"status": "error", "message": str(e)}, status=400)
            
    return JsonResponse({"status": "error", "message": "Method not allowed"}, status=405)

def agent_location_api(request):
    """Xarita uchun agentlar koordinatalarini JSON formatda qaytaradi"""
    # Faqat koordinatasi bor agentlarni olamiz
    agents = AgentProfile.objects.filter(last_lat__isnull=False).select_related('user')
    data = []
    
    now = timezone.now()
    
    for a in agents:
        # Vaqtni hisoblashda None bo'lsa "Noma'lum" deb ketamiz
        if a.last_seen:
            diff = now - a.last_seen
            last_seen_str = f"{diff.seconds // 60} daqiqa oldin"
        else:
            last_seen_str = "Noma'lum"

        data.append({
            "id": a.id,
            "lat": a.last_lat,
            "lng": a.last_lng,
            "name": a.user.full_name,
            "region": str(a.attached_region) if a.attached_region else "Hudud yo'q",
            "last_seen": last_seen_str
        })
    return JsonResponse({"agents": data})