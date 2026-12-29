from pathlib import Path
from django.conf import settings
from django.contrib import admin
from django.http import HttpResponse, HttpResponseNotFound
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView, TokenBlacklistView
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from crm import views
router=DefaultRouter()
router.register('customers',views.CustomerViewSet,basename='customer')
router.register('leads',views.LeadViewSet,basename='lead')
def index(request):
    page=settings.BASE_DIR/'frontend_static'/'index.html'
    if page.is_file(): return HttpResponse(page.read_text(encoding='utf-8'),content_type='text/html')
    return HttpResponseNotFound('Frontend not built. Run Vite development server or Docker Compose.')
urlpatterns=[
    path('',index),path('admin/',admin.site.urls),path('health/',views.health),
    path('api/token/',TokenObtainPairView.as_view()),path('api/token/refresh/',TokenRefreshView.as_view()),path('api/token/logout/',TokenBlacklistView.as_view()),
    path('api/me/',views.me),path('api/owners/',views.owners),path('api/dashboard/',views.dashboard),path('api/reports/sales.csv',views.export),
    path('api/schema/',SpectacularAPIView.as_view(),name='schema'),path('api/docs/',SpectacularSwaggerView.as_view(url_name='schema')),
    path('api/',include(router.urls))]
