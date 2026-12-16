from rest_framework import serializers
from .models import PublicEntity

class PublicEntitySerializer(serializers.ModelSerializer):
    class Meta:
        model = PublicEntity
        fields = (
            'id', 'entity_name', 'entity_type', 'domain', 'industry',
            'sector', 'stage', 'city', 'state', 'country', 'description',
            'source_name', 'source_url', 'source_date', 'last_checked', 'created_at'
        )
