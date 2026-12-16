from rest_framework import viewsets, permissions
from apps.audit.models import AuditEvent
from .models import Idea
from .serializers import IdeaSerializer


class IdeaViewSet(viewsets.ModelViewSet):
    """Provides private CRUD for ideas owned strictly by the authenticated user."""
    serializer_class = IdeaSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        # Strict isolation: users can only see their own private ideas
        return Idea.objects.filter(owner=self.request.user).order_by('-created_at')

    def perform_create(self, serializer):
        idea = serializer.save()
        AuditEvent.objects.create(
            actor=self.request.user,
            action='IDEA_CREATED',
            resource_type='IDEA',
            resource_id=str(idea.id),
            metadata={'domain': idea.domain, 'visibility': idea.visibility, 'is_draft': idea.is_draft},
        )

    def perform_update(self, serializer):
        idea = serializer.save()
        AuditEvent.objects.create(
            actor=self.request.user,
            action='IDEA_UPDATED',
            resource_type='IDEA',
            resource_id=str(idea.id),
            metadata={'domain': idea.domain, 'visibility': idea.visibility},
        )

    def perform_destroy(self, instance):
        idea_id = str(instance.id)
        instance.delete()
        AuditEvent.objects.create(
            actor=self.request.user,
            action='IDEA_DELETED',
            resource_type='IDEA',
            resource_id=idea_id,
        )
