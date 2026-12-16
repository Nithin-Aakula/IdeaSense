import uuid
from django.db import models

class PublicEntity(models.Model):
    ENTITY_TYPE_CHOICES = (
        ('STARTUP', 'Startup / Commercial Venture'),
        ('RESEARCH_LAB', 'Research Lab / Academic Project'),
        ('OPEN_SOURCE', 'Open Source Project / Platform'),
        ('PATENT', 'Published Patent / Application'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    entity_name = models.CharField(max_length=255, db_index=True)
    entity_type = models.CharField(max_length=50, choices=ENTITY_TYPE_CHOICES, default='STARTUP')
    domain = models.CharField(max_length=150, db_index=True, help_text="Industry or tech domain, e.g. IT Services, CleanTech")
    industry = models.CharField(max_length=150, blank=True)
    sector = models.CharField(max_length=150, blank=True)
    stage = models.CharField(max_length=100, blank=True, help_text="e.g. IDEATION, VALIDATION, EARLY_TRACTION, SCALING")
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, default='India', db_index=True)
    description = models.TextField(help_text="Grounded summary of what this entity or innovation does")
    source_name = models.CharField(max_length=100, default='DPIIT India', help_text="e.g. DPIIT India, Global Innovation Directory")
    source_url = models.CharField(max_length=500, blank=True)
    source_date = models.CharField(max_length=50, blank=True)
    last_checked = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['entity_name']
        indexes = [
            models.Index(fields=['entity_name', 'country']),
            models.Index(fields=['domain', 'country']),
        ]

    def __str__(self):
        return f"{self.entity_name} ({self.country} - {self.domain})"
