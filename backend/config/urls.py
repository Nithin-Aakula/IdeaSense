from django.contrib import admin
from django.urls import path, include
from rest_framework.response import Response
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny

@api_view(['GET'])
@authentication_classes([])
@permission_classes([AllowAny])
def health_check(request):
    """Clean public health check endpoint returning service status without exposing internal details."""
    return Response({
        'status': 'healthy',
        'service': 'Idea Sense API',
        'version': '1.0.0',
        'matching_policy': 'Confidential Discovery & Consent-Based Connection'
    })

urlpatterns = [
    path('', health_check, name='api-root'),
    path('admin/', admin.site.urls),
    path('api/health/', health_check, name='health-check'),
    path('api/auth/', include('apps.accounts.urls')),
    path('api/ideas/', include('apps.ideas.urls')),
    path('api/public/', include('apps.public_intelligence.urls')),
    path('api/matching/', include('apps.matching.urls')),
    path('api/connections/', include('apps.connections.urls')),
    path('api/audit/', include('apps.audit.urls')),
]
