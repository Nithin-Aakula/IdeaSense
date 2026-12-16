import logging
from apps.ideas.models import Idea
from apps.public_intelligence.models import PublicEntity
from services.embeddings.service import upsert_idea_embedding, upsert_public_entity_embedding

logger = logging.getLogger(__name__)


def embed_idea_task(idea_id: str, allow_remote: bool = True) -> bool:
    """Background job entrypoint for generating/updating an Idea's vector embedding."""
    try:
        idea = Idea.objects.get(id=idea_id)
        upsert_idea_embedding(idea, allow_remote=allow_remote)
        return True
    except Idea.DoesNotExist:
        logger.warning("Idea %s not found for embedding task.", idea_id)
        return False


def embed_public_entity_task(entity_id: str, allow_remote: bool = True) -> bool:
    """Background job entrypoint for generating/updating a PublicEntity's vector embedding."""
    try:
        entity = PublicEntity.objects.get(id=entity_id)
        upsert_public_entity_embedding(entity, allow_remote=allow_remote)
        return True
    except PublicEntity.DoesNotExist:
        logger.warning("PublicEntity %s not found for embedding task.", entity_id)
        return False
