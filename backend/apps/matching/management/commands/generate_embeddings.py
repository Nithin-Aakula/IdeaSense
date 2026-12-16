from django.core.management.base import BaseCommand
from apps.ideas.models import Idea
from apps.public_intelligence.models import PublicEntity
from services.embeddings.service import upsert_idea_embedding, upsert_public_entity_embedding


class Command(BaseCommand):
    help = "Generate vector embeddings for Ideas and PublicEntities."

    def add_arguments(self, parser):
        parser.add_argument('--limit', type=int, default=200, help="Max public entities to embed")
        parser.add_argument('--local-only', action='store_true', help="Use local deterministic embeddings without remote API calls")

    def handle(self, *args, **options):
        allow_remote = not options['local_only']
        limit = options['limit']

        ideas = Idea.objects.filter(is_draft=False)
        idea_count = 0
        for idea in ideas:
            upsert_idea_embedding(idea, allow_remote=allow_remote)
            idea_count += 1

        entities = PublicEntity.objects.filter(embedding__isnull=True)[:limit]
        entity_count = 0
        for ent in entities:
            upsert_public_entity_embedding(ent, allow_remote=allow_remote)
            entity_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Generated embeddings for {idea_count} ideas and {entity_count} public entities."
            )
        )
