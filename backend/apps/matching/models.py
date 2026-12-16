import uuid
from django.db import models
from pgvector.django import VectorField
from apps.ideas.models import Idea
from apps.public_intelligence.models import PublicEntity


class PortableVectorField(VectorField):
    """
    Uses native pgvector `vector(N)` on PostgreSQL (Supabase) and falls back
    to `TEXT` on SQLite so local offline tests and migrations work identically.
    """
    def db_type(self, connection):
        if connection.vendor == 'sqlite':
            return 'TEXT'
        return super().db_type(connection)


class IdeaEmbedding(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    idea = models.OneToOneField(Idea, on_delete=models.CASCADE, related_name='embedding')
    model_id = models.CharField(max_length=120, default='text-embedding-004')
    vector = PortableVectorField(dimensions=768, null=True, blank=True)
    generated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Embedding for Idea:{self.idea_id} ({self.model_id})"


class PublicEntityEmbedding(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    entity = models.OneToOneField(PublicEntity, on_delete=models.CASCADE, related_name='embedding')
    model_id = models.CharField(max_length=120, default='text-embedding-004')
    vector = PortableVectorField(dimensions=768, null=True, blank=True)
    generated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Embedding for PublicEntity:{self.entity_id} ({self.model_id})"


class MatchRecord(models.Model):
    CANDIDATE_TYPE_CHOICES = (
        ('PUBLIC_ENTITY', 'Public Innovation / Startup'),
        ('PRIVATE_IDEA', 'Private Community Idea'),
    )

    BAND_CHOICES = (
        ('HIGH', 'High Potential Similarity'),
        ('MODERATE', 'Moderate Potential Similarity'),
        ('LOW', 'Low Potential Similarity'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    query_idea = models.ForeignKey(Idea, on_delete=models.CASCADE, related_name='match_records')
    candidate_type = models.CharField(max_length=30, choices=CANDIDATE_TYPE_CHOICES)
    candidate_public_entity = models.ForeignKey(
        PublicEntity, on_delete=models.CASCADE, null=True, blank=True, related_name='matched_in'
    )
    candidate_idea = models.ForeignKey(
        Idea, on_delete=models.CASCADE, null=True, blank=True, related_name='matched_as_candidate'
    )
    score = models.FloatField()
    band = models.CharField(max_length=20, choices=BAND_CHOICES)
    problem_overlap_score = models.FloatField(default=0.0)
    solution_overlap_score = models.FloatField(default=0.0)
    explanation = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-score', '-created_at']
        indexes = [
            models.Index(fields=['query_idea', '-score']),
        ]

    def __str__(self):
        return f"Match {self.band} ({self.score:.2f}) for Idea:{self.query_idea_id}"
