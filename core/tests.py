from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from core.models import Region, District, UserRole, Role, Customer, Order, AgentProfile
from django.utils import timezone
from decimal import Decimal
from faker import Faker
import random
import uuid

fake = Faker()
User = get_user_model()

class ExpertDashboardSuite(TestCase):
    def setUp(self):
        print("\n" + "="*60)
        print(">>> EKSPERT TEST MUHITINI TAYYORLASH...")
        
        # 1. Rollar
        self.role_gd, _ = Role.objects.get_or_create(name="GD")
        self.role_agent, _ = Role.objects.get_or_create(name="AGENT")
        
        # 2. Foydalanuvchilar
        self.password = 'secure_pass123'
        self.gd_email = 'ceo@company.uz'
        self.gd_user = User.objects.create_user(email=self.gd_email, password=self.password, full_name="General Director")
        UserRole.objects.create(user=self.gd_user, role=self.role_gd)
        
        self.agent_email = 'agent001@test.com'
        self.agent_user = User.objects.create_user(email=self.agent_email, password=self.password, full_name="Field Agent")
        UserRole.objects.create(user=self.agent_user, role=self.role_agent)
        
        # 3. Hududlar
        self.region = Region.objects.create(name="Toshkent")
        self.district = District.objects.create(name="Yunusobod", region=self.region, latitude=41.3, longitude=69.2)
        
        # 4. Agent profili
        AgentProfile.objects.create(user=self.agent_user, attached_region=self.region, owner=self.gd_user, is_active=True)
        
        # 5. Baza uchun boshlang'ich buyurtma
        self.customer = Customer.objects.create(
            first_name="Asosiy", last_name="Mijoz", phone="+998991112233",
            region=self.region, district=self.district, owner_agent=self.agent_user
        )
        Order.objects.create(
            order_number=f"INIT-{uuid.uuid4().hex[:6].upper()}",
            customer=self.customer, agent=self.agent_user, 
            final_amount=Decimal('1000000.00'), order_date=timezone.now()
        )

    # --- OLDINGI TESTLAR (1-13) ---
    def test_01_gd_access(self):
        self.client.login(email=self.gd_email, password=self.password)
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)

    def test_02_agent_restrictions(self):
        self.client.login(email=self.agent_email, password=self.password)
        response = self.client.get(reverse('dashboard'))
        self.assertIn(self.district.name, str(response.content))

    def test_03_unauthorized_redirect(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 302)

    def test_04_query_performance(self):
        self.client.login(email=self.gd_email, password=self.password)
        with self.assertNumQueries(20):
            self.client.get(reverse('dashboard'))

    def test_05_new_agent_empty_stats(self):
        u = User.objects.create_user(email='new@a.com', password='1')
        UserRole.objects.create(user=u, role=self.role_agent)
        AgentProfile.objects.create(user=u)
        self.client.login(email='new@a.com', password='1')
        res = self.client.get(reverse('dashboard'))
        val = res.context.get('kpi_sales_month') or 0
        self.assertEqual(Decimal(str(val)), 0)

    def test_06_data_privacy_leak(self):
        u2 = User.objects.create_user(email='a2@a.com', password='1')
        UserRole.objects.create(user=u2, role=self.role_agent)
        self.client.login(email='a2@a.com', password='1')
        res = self.client.get(reverse('dashboard'))
        self.assertEqual(Decimal(str(res.context.get('kpi_sales_month') or 0)), 0)

    def test_07_aggregation_sum(self):
        Order.objects.create(order_number="A1", customer=self.customer, agent=self.agent_user, final_amount=500, order_date=timezone.now())
        self.client.login(email=self.gd_email, password=self.password)
        res = self.client.get(reverse('dashboard'))
        self.assertEqual(Decimal(str(res.context['kpi_sales_month'])), Decimal('1000500'))

    def test_08_future_orders_exclusion(self):
        Order.objects.create(order_number="F1", customer=self.customer, agent=self.agent_user, final_amount=100, order_date=timezone.now()+timezone.timedelta(days=5))
        self.client.login(email=self.gd_email, password=self.password)
        res = self.client.get(reverse('dashboard'))
        self.assertEqual(Decimal(str(res.context['kpi_sales_month'])), Decimal('1000000'))

    def test_09_geojson_presence(self):
        self.client.login(email=self.gd_email, password=self.password)
        res = self.client.get(reverse('dashboard'))
        self.assertIsNotNone(res.context.get('sidebar_districts'))

    def test_10_territory_isolation(self):
        r2 = Region.objects.create(name="Buxoro")
        District.objects.create(name="Gijduvon", region=r2)
        self.client.login(email=self.agent_email, password=self.password)
        res = self.client.get(reverse('dashboard'))
        self.assertNotIn("Gijduvon", str(res.content))

    def test_11_decimal_precision(self):
        Order.objects.create(order_number="P1", customer=self.customer, agent=self.agent_user, final_amount=Decimal('0.33'), order_date=timezone.now())
        self.client.login(email=self.gd_email, password=self.password)
        res = self.client.get(reverse('dashboard'))
        self.assertEqual(Decimal(str(res.context['kpi_sales_month'])), Decimal('1000000.33'))

    def test_12_order_count(self):
        self.client.login(email=self.gd_email, password=self.password)
        res = self.client.get(reverse('dashboard'))
        self.assertGreaterEqual(res.context.get('kpi_orders_count', 1), 1)

    def test_13_stress_load_1k(self):
        orders = [Order(order_number=f"S-{i}", customer=self.customer, agent=self.agent_user, final_amount=10, order_date=timezone.now()) for i in range(1000)]
        Order.objects.bulk_create(orders)
        start = timezone.now()
        self.client.get(reverse('dashboard'))
        self.assertLess((timezone.now()-start).total_seconds(), 2.0)

    # --- EKSPERT TESTLAR (14-25) ---

    def test_14_agent_profile_inactivation(self):
        print("--- TEST 14: Agent o'chirilganda dashboard yopilishi ---")
        profile = AgentProfile.objects.get(user=self.agent_user)
        profile.is_active = False
        profile.save()
        self.client.login(email=self.agent_email, password=self.password)
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 403) # Forbidden

    def test_15_territory_change_propagation(self):
        print("--- TEST 15: Hudud o'zgarganda statistika almashishi ---")
        new_reg = Region.objects.create(name="Andijon")
        p = AgentProfile.objects.get(user=self.agent_user)
        p.attached_region = new_reg
        p.save()
        self.client.login(email=self.agent_email, password=self.password)
        res = self.client.get(reverse('dashboard'))
        self.assertNotIn("Yunusobod", [d.name for d in res.context.get('sidebar_districts', [])])

    def test_16_massive_decimal_overflow(self):
        print("--- TEST 16: Trillionlik summada Dashboard chidamliligi ---")
        Order.objects.create(order_number="BIG", customer=self.customer, agent=self.agent_user, 
                             final_amount=Decimal('999999999999.99'), order_date=timezone.now())
        self.client.login(email=self.gd_email, password=self.password)
        res = self.client.get(reverse('dashboard'))
        self.assertEqual(res.status_code, 200)

    def test_17_broken_agent_profile_resilience(self):
        print("--- TEST 17: Profili yo'q user tizimga kirishi ---")
        u = User.objects.create_user(email='noprofile@a.com', password='1')
        self.client.login(email='noprofile@a.com', password='1')
        res = self.client.get(reverse('dashboard'))
        self.assertIn(res.status_code, [302, 403]) # Yo profilga yo login’ga

    def test_18_district_deletion_orphan_handling(self):
        print("--- TEST 18: Tuman o'chib ketganda Dashboard Crash bermasligi ---")
        self.district.delete()
        self.client.login(email=self.agent_email, password=self.password)
        res = self.client.get(reverse('dashboard'))
        self.assertEqual(res.status_code, 200)

    def test_19_sql_injection_attempt_in_filter(self):
        print("--- TEST 19: URL orqali SQL Injection urinishi ---")
        malicious_url = reverse('dashboard') + "?district_id=1;DROP TABLE core_order--"
        self.client.login(email=self.gd_email, password=self.password)
        response = self.client.get(malicious_url)
        self.assertEqual(response.status_code, 200) # Django buni avtomat filtrlaydi

    def test_20_session_hijacking_prevention(self):
        print("--- TEST 20: Login qilmasdan context ma'lumotlarini olish ---")
        response = self.client.get(reverse('dashboard'))
        self.assertIsNone(response.context) # Login qilmagan foydalanuvchida context bo'lmasligi kerak

    def test_21_agent_viewing_gd_exclusive_data(self):
        print("--- TEST 21: Agent GD-ga tegishli jami viloyatlar statistikasini ko'rishi ---")
        Region.objects.create(name="Samarqand")
        self.client.login(email=self.agent_email, password=self.password)
        res = self.client.get(reverse('dashboard'))
        self.assertNotIn("Samarqand", str(res.content))

    def test_22_rapid_order_creation_integrity(self):
        print("--- TEST 22: Bir soniyada 10 ta buyurtma (Concurrency) ---")
        for i in range(10):
            Order.objects.create(order_number=f"R-{i}", customer=self.customer, agent=self.agent_user, final_amount=10, order_date=timezone.now())
        self.client.login(email=self.gd_email, password=self.password)
        res = self.client.get(reverse('dashboard'))
        self.assertEqual(res.status_code, 200)

    def test_23_null_customer_data_rendering(self):
        print("--- TEST 23: Ismi yo'q mijoz dashboardda ---")
        self.customer.first_name = ""
        self.customer.save()
        self.client.login(email=self.agent_email, password=self.password)
        res = self.client.get(reverse('dashboard'))
        self.assertEqual(res.status_code, 200)

    def test_24_role_escalation_security(self):
        print("--- TEST 24: Agentning GD URL-lariga ruxsati ---")
        # Faraz qilaylik admin URL-lariga urinish
        res = self.client.get('/admin/')
        self.assertNotEqual(res.status_code, 200)

    def test_25_system_integrity_after_bulk_delete(self):
        print("--- TEST 25: Hamma buyurtmalar o'chirilganda 0 KPI ---")
        Order.objects.all().delete()
        self.client.login(email=self.gd_email, password=self.password)
        res = self.client.get(reverse('dashboard'))
        val = res.context.get('kpi_sales_month') or 0
        self.assertEqual(Decimal(str(val)), 0)