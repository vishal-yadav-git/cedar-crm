from .models import Customer, Lead
def role(user):
    if user.is_superuser or user.groups.filter(name='Admin').exists(): return 'Admin'
    if user.groups.filter(name='Manager').exists(): return 'Manager'
    return 'Sales'
def customers_for(user):
    qs=Customer.objects.select_related('owner')
    return qs if role(user) in ('Admin','Manager') else qs.filter(owner=user)
def leads_for(user):
    return Lead.objects.select_related('customer','customer__owner').filter(customer__in=customers_for(user))
