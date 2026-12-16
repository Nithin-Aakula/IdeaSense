import uuid
from django.db import models
from django.contrib.auth.models import User


class AuditEvent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    actor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=100)  # e.g., IDEA_CREATED, IDEA_VIEWED, CONSENT_GRANTED
    resource_type = models.CharField(max_length=50)  # e.g., IDEA, MATCH, CONNECTION
    resource_id = models.CharField(max_length=100)
    # Metadata intentionally excludes sensitive raw idea text and passwords
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.action} on {self.resource_type}:{self.resource_id} at {self.created_at}"


class AbuseReport(models.Model):
    REASON_CHOICES = (
        ('POTENTIAL_REIDENTIFICATION', 'Summary risks exposing identity'),
        ('INACCURATE_MATCH', 'Significantly inaccurate or unrelated match'),
        ('SPAM_OR_HARASSMENT', 'Spam, abuse, or unsolicited solicitation'),
        ('TAKEDOWN_REQUEST', 'Content or takedown request'),
    )
    STATUS_CHOICES = (
        ('OPEN', 'Open'),
        ('UNDER_REVIEW', 'Under Review'),
        ('RESOLVED', 'Resolved'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='filed_reports')
    target_type = models.CharField(max_length=40)  # 'MATCH', 'CONNECTION', 'PUBLIC_ENTITY'
    target_id = models.CharField(max_length=100)
    reason = models.CharField(max_length=50, choices=REASON_CHOICES)
    details = models.TextField(max_length=1000, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='OPEN')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class UserBlock(models.Model):
    """Prevents a blocked user from sending connection requests or messaging."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    blocker = models.ForeignKey(User, on_delete=models.CASCADE, related_name='blocking')
    blocked_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='blocked_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('blocker', 'blocked_user')
        ordering = ['-created_at']
