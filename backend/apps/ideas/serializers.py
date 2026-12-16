from rest_framework import serializers
from .models import Idea, IdeaVersion

class IdeaVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = IdeaVersion
        fields = ('id', 'version_number', 'content_snapshot', 'created_at')

class IdeaSerializer(serializers.ModelSerializer):
    versions = IdeaVersionSerializer(many=True, read_only=True)

    class Meta:
        model = Idea
        fields = (
            'id', 'title', 'problem_statement', 'proposed_solution',
            'target_users', 'domain', 'keywords', 'development_stage',
            'visibility', 'is_draft', 'created_at', 'updated_at', 'versions'
        )
        read_only_fields = ('id', 'created_at', 'updated_at')

    def create(self, validated_data):
        validated_data['owner'] = self.context['request'].user
        idea = super().create(validated_data)
        # Create initial Version 1 snapshot
        IdeaVersion.objects.create(
            idea=idea,
            version_number=1,
            content_snapshot={
                'title': idea.title,
                'problem_statement': idea.problem_statement,
                'proposed_solution': idea.proposed_solution,
                'target_users': idea.target_users,
                'domain': idea.domain,
                'development_stage': idea.development_stage,
                'visibility': idea.visibility,
            }
        )
        return idea

    def update(self, instance, validated_data):
        idea = super().update(instance, validated_data)
        latest_version = instance.versions.first()
        next_ver = (latest_version.version_number + 1) if latest_version else 1
        IdeaVersion.objects.create(
            idea=idea,
            version_number=next_ver,
            content_snapshot={
                'title': idea.title,
                'problem_statement': idea.problem_statement,
                'proposed_solution': idea.proposed_solution,
                'target_users': idea.target_users,
                'domain': idea.domain,
                'development_stage': idea.development_stage,
                'visibility': idea.visibility,
            }
        )
        return idea
