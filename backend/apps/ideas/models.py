import uuid
from django.db import models
from django.contrib.auth.models import User

class Idea(models.Model):
    VISIBILITY_CHOICES = (
        ('PRIVATE_MATCHING', 'Private Matching Only'),
        ('DISCOVERABLE_SUMMARY', 'Discoverable Anonymised Summary'),
        ('PUBLIC', 'Public (Fully Visible)'),
        ('INACTIVE', 'Inactive / Paused'),
    )

    STAGE_CHOICES = (
        ('CONCEPT', 'Concept / Early Ideation'),
        ('RESEARCH', 'Research & Feasibility'),
        ('PROTOTYPE', 'Prototype / MVP'),
        ('VALIDATION', 'Validation / Early Users'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ideas')
    title = models.CharField(max_length=255)
    problem_statement = models.TextField()
    proposed_solution = models.TextField()
    target_users = models.TextField(blank=True)
    domain = models.CharField(max_length=100, help_text="e.g. HealthTech, ClimateTech, EdTech")
    keywords = models.JSONField(default=list, blank=True)
    development_stage = models.CharField(max_length=50, choices=STAGE_CHOICES, default='CONCEPT')
    visibility = models.CharField(max_length=50, choices=VISIBILITY_CHOICES, default='PRIVATE_MATCHING')
    is_draft = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.title} ({self.owner.username})"

class IdeaVersion(models.Model):
    """Immutable snapshot of an idea at a specific edit point."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    idea = models.ForeignKey(Idea, on_delete=models.CASCADE, related_name='versions')
    version_number = models.PositiveIntegerField()
    content_snapshot = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-version_number']
        unique_together = ('idea', 'version_number')

    def __str__(self):
        return f"{self.idea.title} - v{self.version_number}"
