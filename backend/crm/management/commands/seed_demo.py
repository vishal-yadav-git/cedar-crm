import os
from django.contrib.auth.models import User, Group
from django.core.management.base import BaseCommand, CommandError
from crm.models import Customer, Lead
from crm.views import invalidate
from datetime import date, timedelta
class Command(BaseCommand):
    help='Create fictional demo data; requires an explicit demo password.'
    def handle(self,*args,**kwargs):
        password=os.getenv('CRM_DEMO_PASSWORD')
        if not password or len(password)<12: raise CommandError('Set CRM_DEMO_PASSWORD (12+ characters).')
        users={}
        for username, label in [('demo_admin','Admin'),('demo_manager','Manager'),('demo_sales','Sales')]:
            group,_=Group.objects.get_or_create(name=label)
            user,created=User.objects.get_or_create(username=username)
            if created:
                user.set_password(password); user.save()
            user.groups.add(group); users[label]=user
        records=[('Aarav Mehta','Northstar Labs','ERP onboarding',125000,'proposal'),('Isha Shah','Bluepine Systems','Analytics rollout',85000,'qualified'),('Dev Rao','Meridian Works','Support renewal',56000,'won'),('Mira Joshi','Orchid Digital','CRM pilot',42000,'new'),('Neel Patel','Horizon Retail','Inventory integration',97000,'proposal'),('Tara Singh','Pebble Studio','Website migration',35000,'lost')]
        for i,(name,company,title,value,stage) in enumerate(records):
            customer,_=Customer.objects.get_or_create(company=company,name=name,defaults={'owner':users['Sales' if i%2==0 else 'Manager'],'email':f'contact{i+1}@example.invalid'})
            Lead.objects.get_or_create(title=title,customer=customer,defaults={'value':value,'stage':stage,'close_date':date.today()+timedelta(days=7+i*3)})
        invalidate(); self.stdout.write(self.style.SUCCESS('Demo data ready: demo_admin, demo_manager, demo_sales'))
