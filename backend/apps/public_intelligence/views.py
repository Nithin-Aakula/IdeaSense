from rest_framework import generics, permissions
from django.db.models import Q
from .models import PublicEntity
from .serializers import PublicEntitySerializer

class PublicEntityListView(generics.ListAPIView):
    """Public search and discovery API for recognized startups and global innovations."""
    serializer_class = PublicEntitySerializer
    authentication_classes = []
    permission_classes = [permissions.AllowAny]
    throttle_scope = 'public_search'

    def get_queryset(self):
        queryset = PublicEntity.objects.all()
        q = self.request.query_params.get('q', '').strip()
        country = self.request.query_params.get('country', '').strip()
        domain = self.request.query_params.get('domain', '').strip()
        stage = self.request.query_params.get('stage', '').strip()

        if q:
            queryset = queryset.filter(
                Q(entity_name__icontains=q) |
                Q(description__icontains=q) |
                Q(domain__icontains=q) |
                Q(industry__icontains=q) |
                Q(sector__icontains=q) |
                Q(city__icontains=q)
            )

        if country:
            if country.lower() == 'india':
                queryset = queryset.filter(country__iexact='India')
            elif country.lower() == 'global':
                queryset = queryset.exclude(country__iexact='India')
            else:
                queryset = queryset.filter(country__iexact=country)

        if domain:
            queryset = queryset.filter(domain__icontains=domain)

        if stage:
            queryset = queryset.filter(stage__iexact=stage)

        limit = int(self.request.query_params.get('limit', 50))
        return queryset[:min(limit, 100)]

class PublicEntityDetailView(generics.RetrieveAPIView):
    queryset = PublicEntity.objects.all()
    serializer_class = PublicEntitySerializer
    authentication_classes = []
    permission_classes = [permissions.AllowAny]
