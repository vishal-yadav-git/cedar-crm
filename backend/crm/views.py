import csv, uuid
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import connection, transaction
from django.db.models import Count, Sum, Q
from django.db.models.deletion import ProtectedError
from django.http import HttpResponse, JsonResponse
from rest_framework import viewsets, filters, status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError, PermissionDenied
from drf_spectacular.utils import extend_schema
from .models import Lead
from .serializers import CustomerSerializer, LeadSerializer, ProfileSerializer, OwnerSerializer
from .access import role, customers_for, leads_for
def invalidate():
    transaction.on_commit(lambda:cache.set('crm:revision',uuid.uuid4().hex,timeout=None))
class MutationMixin:
    def perform_create(self, serializer):
        serializer.save(); invalidate()
    def perform_update(self, serializer):
        serializer.save(); invalidate()
    def perform_destroy(self, instance):
        if role(self.request.user)=='Sales': raise PermissionDenied('Only managers and admins can delete records.')
        try: instance.delete()
        except ProtectedError: raise ValidationError('Remove associated deals before deleting this customer.')
        invalidate()
class CustomerViewSet(MutationMixin, viewsets.ModelViewSet):
    serializer_class=CustomerSerializer
    filter_backends=[filters.SearchFilter,filters.OrderingFilter]
    search_fields=['name','company','email']
    ordering_fields=['name','company','created_at']
    def get_queryset(self): return customers_for(self.request.user)
    def perform_create(self, serializer):
        serializer.save(owner=serializer.validated_data.get('owner',self.request.user)); invalidate()
class LeadViewSet(MutationMixin, viewsets.ModelViewSet):
    serializer_class=LeadSerializer
    filter_backends=[filters.SearchFilter,filters.OrderingFilter]
    search_fields=['title','customer__company','customer__name']
    ordering_fields=['value','updated_at','close_date']
    def get_queryset(self):
        qs=leads_for(self.request.user)
        stage=self.request.query_params.get('stage')
        return qs.filter(stage=stage) if stage else qs
@extend_schema(responses=ProfileSerializer)
@api_view(['GET'])
def me(request): return Response({'id':request.user.pk,'username':request.user.username,'role':role(request.user)})
@extend_schema(responses=OwnerSerializer(many=True))
@api_view(['GET'])
def owners(request):
    qs=get_user_model().objects.filter(is_active=True)
    if role(request.user)=='Sales': qs=qs.filter(pk=request.user.pk)
    return Response(list(qs.values('id','username').order_by('username')))
def summary(qs, customer_count):
    aggregates=list(qs.values('stage').annotate(count=Count('id'),total=Sum('value')))
    data={i['stage']:i for i in aggregates}
    stages=[{'stage':s,'label':label,'count':data.get(s,{}).get('count',0),'value':str(data.get(s,{}).get('total',0))} for s,label in Lead.Stage.choices]
    won=data.get('won',{}); lost=data.get('lost',{})
    closed=won.get('count',0)+lost.get('count',0)
    return {'customers':customer_count,'deals':sum(x['count'] for x in stages),'pipeline':str(sum(Decimal(x['value']) for x in stages if x['stage'] not in ('won','lost'))),'won_revenue':str(won.get('total',0)),'win_rate':round(100*won.get('count',0)/closed,1) if closed else 0,'stages':stages}
@api_view(['GET'])
def dashboard(request):
    revision=cache.get('crm:revision','initial')
    key=f'crm:dashboard:{request.user.pk}:{role(request.user)}:{revision}'
    data=cache.get(key)
    if data is None:
        data=summary(leads_for(request.user),customers_for(request.user).count())
        cache.set(key,data,60)
    return Response(data)
def csv_safe(value):
    text=str(value or '')
    return "'"+text if text.lstrip().startswith(('=','+','-','@')) else text
@api_view(['GET'])
def export(request):
    response=HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition']='attachment; filename="cedar-sales-report.csv"'
    writer=csv.writer(response)
    writer.writerow(['Deal','Company','Owner','Stage','Value INR','Expected close'])
    for lead in leads_for(request.user).iterator():
        writer.writerow([csv_safe(lead.title),csv_safe(lead.customer.company),csv_safe(lead.customer.owner.username),lead.stage,lead.value,lead.close_date or ''])
    return response
def health(request):
    try:
        with connection.cursor() as cursor: cursor.execute('SELECT 1')
        cache.set('crm:health','ok',10)
        if cache.get('crm:health')!='ok': raise RuntimeError('Cache unavailable')
    except Exception: return JsonResponse({'status':'unhealthy'},status=503)
    return JsonResponse({'status':'ok'})
