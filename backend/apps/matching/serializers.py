from rest_framework import serializers
from services.disclosure.policy import build_policy_approved_summary
from .models import MatchRecord


class MatchRecordSerializer(serializers.ModelSerializer):
    domain = serializers.SerializerMethodField()
    stage = serializers.SerializerMethodField()
    public_entity = serializers.SerializerMethodField()
    anonymized_summary = serializers.SerializerMethodField()

    class Meta:
        model = MatchRecord
        fields = (
            'id',
            'candidate_type',
            'band',
            'problem_overlap_score',
            'solution_overlap_score',
            'explanation',
            'domain',
            'stage',
            'public_entity',
            'anonymized_summary',
            'created_at',
        )

    def get_domain(self, obj: MatchRecord) -> str:
        if obj.candidate_type == 'PUBLIC_ENTITY' and obj.candidate_public_entity:
            return obj.candidate_public_entity.domain
        if obj.candidate_type == 'PRIVATE_IDEA' and obj.candidate_idea:
            return obj.candidate_idea.domain
        return ""

    def get_stage(self, obj: MatchRecord) -> str:
        if obj.candidate_type == 'PUBLIC_ENTITY' and obj.candidate_public_entity:
            return obj.candidate_public_entity.stage
        if obj.candidate_type == 'PRIVATE_IDEA' and obj.candidate_idea:
            return obj.candidate_idea.development_stage
        return ""

    def get_public_entity(self, obj: MatchRecord):
        if obj.candidate_type == 'PUBLIC_ENTITY' and obj.candidate_public_entity:
            ent = obj.candidate_public_entity
            return {
                'id': str(ent.id),
                'entity_name': ent.entity_name,
                'entity_type': ent.entity_type,
                'country': ent.country,
                'city': ent.city,
                'state': ent.state,
                'description': ent.description,
                'source_name': ent.source_name,
                'source_url': ent.source_url,
            }
        return None

    def get_anonymized_summary(self, obj: MatchRecord):
        # Strict privacy boundary: NEVER expose candidate_idea.title, owner, or raw text
        if obj.candidate_type == 'PRIVATE_IDEA' and obj.candidate_idea:
            return build_policy_approved_summary(obj.candidate_idea, obj.explanation)
        return None
