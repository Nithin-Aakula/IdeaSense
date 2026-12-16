from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import AbuseReport, UserBlock, AuditEvent
from .serializers import AbuseReportSerializer, UserBlockSerializer


class AbuseReportCreateListView(generics.ListCreateAPIView):
    """Allows authenticated users to report sensitive matches, abuse, or takedowns."""
    serializer_class = AbuseReportSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return AbuseReport.objects.filter(reporter=self.request.user)

    def perform_create(self, serializer):
        report = serializer.save(reporter=self.request.user)
        AuditEvent.objects.create(
            actor=self.request.user,
            action='ABUSE_REPORT_FILED',
            resource_type=report.target_type,
            resource_id=report.target_id,
            metadata={'reason': report.reason},
        )


class UserBlockListCreateView(APIView):
    """Allows users to block counterparts or view active blocks."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        blocks = UserBlock.objects.filter(blocker=request.user)
        return Response(UserBlockSerializer(blocks, many=True).data)

    def post(self, request):
        blocked_user_id = request.data.get('blocked_user')
        target = get_object_or_404(User, id=blocked_user_id)
        if target.id == request.user.id:
            return Response({'detail': 'Cannot block yourself.'}, status=status.HTTP_400_BAD_REQUEST)
        block, _ = UserBlock.objects.get_or_create(blocker=request.user, blocked_user=target)
        AuditEvent.objects.create(
            actor=request.user,
            action='USER_BLOCKED',
            resource_type='USER',
            resource_id=str(target.id),
        )
        return Response(UserBlockSerializer(block).data, status=status.HTTP_201_CREATED)
