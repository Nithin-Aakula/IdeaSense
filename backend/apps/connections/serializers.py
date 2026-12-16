from rest_framework import serializers
from apps.consent.models import ConsentRecord
from services.disclosure.policy import (
    build_policy_approved_summary,
    build_consented_disclosure_payload,
)
from .models import ConnectionRequest, CollaborationMessage


class ConsentScopeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConsentRecord
        fields = (
            'share_display_name',
            'share_email',
            'share_broad_location',
            'share_idea_title',
            'share_problem_statement',
            'share_proposed_solution',
        )


class ConnectionRequestSerializer(serializers.ModelSerializer):
    direction = serializers.SerializerMethodField()
    match_band = serializers.CharField(source='match.band', read_only=True)
    domain = serializers.SerializerMethodField()
    anonymized_summary = serializers.SerializerMethodField()
    other_party_disclosure = serializers.SerializerMethodField()
    my_disclosure = serializers.SerializerMethodField()

    class Meta:
        model = ConnectionRequest
        fields = (
            'id',
            'match_id',
            'direction',
            'status',
            'intro_message',
            'match_band',
            'domain',
            'anonymized_summary',
            'other_party_disclosure',
            'my_disclosure',
            'created_at',
            'updated_at',
        )

    def get_direction(self, obj: ConnectionRequest) -> str:
        user = self.context['request'].user
        return 'OUTGOING' if obj.requester_id == user.id else 'INCOMING'

    def get_domain(self, obj: ConnectionRequest) -> str:
        if obj.match.candidate_idea:
            return obj.match.candidate_idea.domain
        return obj.match.query_idea.domain

    def get_anonymized_summary(self, obj: ConnectionRequest) -> str:
        user = self.context['request'].user
        # Show anonymized summary of the *other* party's idea
        if obj.requester_id == user.id and obj.match.candidate_idea:
            return build_policy_approved_summary(obj.match.candidate_idea, obj.match.explanation)
        return build_policy_approved_summary(obj.match.query_idea, obj.match.explanation)

    def get_other_party_disclosure(self, obj: ConnectionRequest):
        if obj.status != 'ACCEPTED':
            return {'shared': False, 'fields': {}}

        user = self.context['request'].user
        if obj.requester_id == user.id:
            other_user = obj.recipient
            other_idea = obj.match.candidate_idea
        else:
            other_user = obj.requester
            other_idea = obj.match.query_idea

        consent = obj.consents.filter(user=other_user).first()
        return build_consented_disclosure_payload(other_user, other_idea, consent)

    def get_my_disclosure(self, obj: ConnectionRequest):
        user = self.context['request'].user
        my_idea = obj.match.query_idea if obj.requester_id == user.id else obj.match.candidate_idea
        consent = obj.consents.filter(user=user).first()
        return build_consented_disclosure_payload(user, my_idea, consent)


class CollaborationMessageSerializer(serializers.ModelSerializer):
    is_mine = serializers.SerializerMethodField()
    sender_label = serializers.SerializerMethodField()

    class Meta:
        model = CollaborationMessage
        fields = ('id', 'body', 'is_mine', 'sender_label', 'created_at')

    def get_is_mine(self, obj: CollaborationMessage) -> bool:
        return obj.sender_id == self.context['request'].user.id

    def get_sender_label(self, obj: CollaborationMessage) -> str:
        if obj.sender_id == self.context['request'].user.id:
            return 'You'
        consent = obj.connection.consents.filter(user=obj.sender, decision='GRANTED').first()
        if consent and consent.share_display_name:
            profile = getattr(obj.sender, 'profile', None)
            return profile.display_name if profile and profile.display_name else obj.sender.username
        return 'Connected Innovator'
