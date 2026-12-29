from decimal import Decimal
from django.contrib.auth import get_user_model
from rest_framework import serializers
from .models import Customer, Lead
from .access import role, customers_for
class CustomerSerializer(serializers.ModelSerializer):
    owner_name=serializers.CharField(source='owner.username',read_only=True)
    owner=serializers.PrimaryKeyRelatedField(queryset=get_user_model().objects.filter(is_active=True),required=False)
    class Meta:
        model=Customer
        fields=['id','name','company','email','phone','owner','owner_name','created_at']
    def validate_owner(self, owner):
        user=self.context['request'].user
        if role(user)=='Sales' and owner!=user:
            raise serializers.ValidationError('Sales users can only assign themselves.')
        return owner
class LeadSerializer(serializers.ModelSerializer):
    company=serializers.CharField(source='customer.company',read_only=True)
    owner_name=serializers.CharField(source='customer.owner.username',read_only=True)
    value=serializers.DecimalField(max_digits=12,decimal_places=2,min_value=Decimal('0'))
    class Meta:
        model=Lead
        fields=['id','title','customer','company','owner_name','value','stage','close_date','notes','created_at','updated_at']
    def validate_customer(self, customer):
        if not customers_for(self.context['request'].user).filter(pk=customer.pk).exists():
            raise serializers.ValidationError('Customer is not accessible.')
        return customer
class ProfileSerializer(serializers.Serializer):
    id=serializers.IntegerField()
    username=serializers.CharField()
    role=serializers.CharField()
class OwnerSerializer(serializers.Serializer):
    id=serializers.IntegerField()
    username=serializers.CharField()
