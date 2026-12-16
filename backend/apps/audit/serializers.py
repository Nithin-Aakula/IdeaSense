from rest_framework import serializers
from .models import AbuseReport, UserBlock


class AbuseReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = AbuseReport
        fields = ('id', 'target_type', 'target_id', 'reason', 'details', 'status', 'created_at')
        read_only_fields = ('id', 'status', 'created_at')


class UserBlockSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserBlock
        fields = ('id', 'blocked_user', 'created_at')
        read_only_fields = ('id', 'created_at')
