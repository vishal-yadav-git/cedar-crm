from django.contrib import admin
from .models import Customer, Lead
@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display=['company','name','owner','created_at']
    search_fields=['company','name','email']
@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display=['title','customer','stage','value','updated_at']
    list_filter=['stage']
    search_fields=['title','customer__company']
