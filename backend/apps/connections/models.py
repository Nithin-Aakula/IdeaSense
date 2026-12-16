import uuid
from django.db import models
from django.contrib.auth.models import User
from apps.matching.models import MatchRecord


class ConnectionRequest(models.Model):
    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('ACCEPTED', 'Accepted'),
        ('DECLINED', 'Declined'),
        ('IGNORED', 'Ignored'),
        ('WITHDRAWN', 'Withdrawn'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    match = models.ForeignKey(MatchRecord, on_delete=models.CASCADE, related_name='connection_requests')
    requester = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_connection_requests')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_connection_requests')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING', db_index=True)
    intro_message = models.TextField(max_length=1000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recipient', 'status']),
            models.Index(fields=['requester', 'status']),
        ]

    def __str__(self):
        return f"ConnectionRequest({self.status}) {self.requester_id} -> {self.recipient_id}"


class CollaborationMessage(models.Model):
    """Controlled communication space unlocked only after mutual acceptance."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    connection = models.ForeignKey(ConnectionRequest, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='collaboration_messages')
    body = models.TextField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"Msg in {self.connection_id} by {self.sender_id}"
