from decimal import Decimal
from django.contrib.auth.models import User, Group
from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient
from .models import Customer, Lead
import tempfile
from pathlib import Path
class CRMTests(TestCase):
    def setUp(self):
        cache.clear()
        self.sales=User.objects.create_user('sales',password='Strong-demo-pass123')
        self.other=User.objects.create_user('other',password='Strong-demo-pass123')
        self.manager=User.objects.create_user('manager',password='Strong-demo-pass123')
        self.manager.groups.add(Group.objects.create(name='Manager'))
        self.c1=Customer.objects.create(name='A',company='Alpha',owner=self.sales)
        self.c2=Customer.objects.create(name='B',company='Beta',owner=self.other)
        self.l1=Lead.objects.create(title='Deal A',customer=self.c1,value=100,stage='won')
        self.l2=Lead.objects.create(title='Deal B',customer=self.c2,value=200,stage='proposal')
        self.client=APIClient()
    def auth(self,user): self.client.force_authenticate(user)
    def test_requires_login(self):
        self.assertEqual(self.client.get('/api/customers/').status_code,401)
    def test_jwt_login_refresh(self):
        response=self.client.post('/api/token/',{'username':'sales','password':'Strong-demo-pass123'},format='json')
        self.assertEqual(response.status_code,200)
        self.client.credentials(HTTP_AUTHORIZATION='Bearer '+response.data['access'])
        self.assertEqual(self.client.get('/api/me/').data['role'],'Sales')
        self.assertEqual(self.client.post('/api/token/refresh/',{'refresh':response.data['refresh']},format='json').status_code,200)
    def test_sales_scope(self):
        self.auth(self.sales)
        self.assertEqual(self.client.get('/api/customers/').data['count'],1)
        self.assertEqual(self.client.get(f'/api/customers/{self.c2.pk}/').status_code,404)
        self.assertEqual(self.client.get('/api/leads/').data['count'],1)
        self.assertEqual(self.client.patch(f'/api/leads/{self.l2.pk}/',{'stage':'won'},format='json').status_code,404)
    def test_manager_scope(self):
        self.auth(self.manager)
        self.assertEqual(self.client.get('/api/customers/').data['count'],2)
        self.assertEqual(self.client.get('/api/leads/').data['count'],2)
    def test_owner_assignment(self):
        self.auth(self.sales)
        self.assertEqual(self.client.post('/api/customers/',{'name':'C','company':'Gamma','owner':self.other.pk},format='json').status_code,400)
        result=self.client.post('/api/customers/',{'name':'C','company':'Gamma'},format='json')
        self.assertEqual(result.status_code,201);self.assertEqual(result.data['owner'],self.sales.pk)
    def test_cross_customer_and_negative_value(self):
        self.auth(self.sales)
        for customer,value in [(self.c2.pk,10),(self.c1.pk,-10)]:
            self.assertEqual(self.client.post('/api/leads/',{'title':'C','customer':customer,'value':value},format='json').status_code,400)
    def test_stage_update(self):
        self.auth(self.sales)
        self.assertEqual(self.client.patch(f'/api/leads/{self.l1.pk}/',{'stage':'proposal'},format='json').status_code,200)
        self.l1.refresh_from_db();self.assertEqual(self.l1.stage,'proposal')
    def test_delete_and_protection(self):
        self.auth(self.sales)
        self.assertEqual(self.client.delete(f'/api/leads/{self.l1.pk}/').status_code,403)
        self.auth(self.manager)
        self.assertEqual(self.client.delete(f'/api/customers/{self.c1.pk}/').status_code,400)
        self.assertEqual(self.client.delete(f'/api/leads/{self.l1.pk}/').status_code,204)
        self.assertEqual(self.client.delete(f'/api/customers/{self.c1.pk}/').status_code,204)
    def test_dashboard_scope_and_cache(self):
        self.auth(self.sales)
        d=self.client.get('/api/dashboard/').data
        self.assertEqual(d['customers'],1);self.assertEqual(Decimal(d['won_revenue']),100);self.assertEqual(d['win_rate'],100)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.patch(f'/api/leads/{self.l1.pk}/',{'stage':'new'},format='json')
        self.assertEqual(Decimal(self.client.get('/api/dashboard/').data['pipeline']),100)
        self.auth(self.manager)
        self.assertEqual(Decimal(self.client.get('/api/dashboard/').data['pipeline']),300)
    def test_csv_scoped_and_safe(self):
        self.l1.title='=2+2';self.l1.save()
        self.auth(self.sales)
        content=self.client.get('/api/reports/sales.csv').content.decode()
        self.assertIn("'=2+2",content);self.assertNotIn('Beta',content)
    def test_daily_report(self):
        with tempfile.TemporaryDirectory() as d:
            call_command('daily_report',directory=d)
            self.assertIn('Won revenue',next(Path(d).glob('*.csv')).read_text())
