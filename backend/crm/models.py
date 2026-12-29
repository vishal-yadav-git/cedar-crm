from django.conf import settings
from django.db import models
class Customer(models.Model):
    name=models.CharField(max_length=160)
    company=models.CharField(max_length=160)
    email=models.EmailField(blank=True)
    phone=models.CharField(max_length=32,blank=True)
    owner=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name='customers')
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering=['-created_at','-id']
        indexes=[models.Index(fields=['owner','created_at'])]
    def __str__(self): return self.company
class Lead(models.Model):
    class Stage(models.TextChoices):
        NEW='new','New'
        QUALIFIED='qualified','Qualified'
        PROPOSAL='proposal','Proposal'
        WON='won','Won'
        LOST='lost','Lost'
    title=models.CharField(max_length=180)
    customer=models.ForeignKey(Customer,on_delete=models.PROTECT,related_name='leads')
    value=models.DecimalField(max_digits=12,decimal_places=2,default=0)
    stage=models.CharField(max_length=16,choices=Stage.choices,default=Stage.NEW)
    close_date=models.DateField(null=True,blank=True)
    notes=models.TextField(blank=True,max_length=4000)
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now=True)
    class Meta:
        ordering=['-updated_at','-id']
        indexes=[models.Index(fields=['stage','updated_at'])]
        constraints=[models.CheckConstraint(condition=models.Q(value__gte=0), name='lead_value_nonnegative')]
    def __str__(self): return self.title
