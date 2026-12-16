import uuid
from django.db import models
from django.contrib.auth.models import User
from apps.connections.models import ConnectionRequest


class ConsentRecord(models.Model):
    DECISION_CHOICES = (
        ('GRANTED', 'Granted'),
        ('DECLINED', 'Declined'),
        ('REVOKED', 'Revoked'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    connection = models.ForeignKey(ConnectionRequest, on_delete=models.CASCADE, related_name='consents')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='consent_records')
    decision = models.CharField(max_length=20, choices=DECISION_CHOICES, default='GRANTED')

    # Granular progressive-disclosure permissions
    share_display_name = models.BooleanField(default=True)
    share_email = models.BooleanField(default=False)
    share_broad_location = models.BooleanField(default=True)
    share_idea_title = models.BooleanField(default=False)
    share_problem_statement = models.BooleanField(default=False)
    share_proposed_solution = models.BooleanField(default=False)

    decided_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('connection', 'user')
        ordering = ['-decided_at']

    def __str__(self):
        return f"Consent({self.decision}) user={self.user_id} conn={self.connection_id}"
