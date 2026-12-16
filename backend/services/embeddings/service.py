import os
import re
import math
import hashlib
import logging
from typing import List, Tuple
from services.ai_providers.gemini.provider import GeminiProvider
from services.ai_providers.nvidia.provider import NvidiaProvider
from apps.ideas.models import Idea
from apps.public_intelligence.models import PublicEntity
from apps.matching.models import IdeaEmbedding, PublicEntityEmbedding

logger = logging.getLogger(__name__)

EMBEDDING_DIM = 768


def get_ai_provider(provider_name: str = None):
    name = (provider_name or os.getenv('DEFAULT_AI_PROVIDER', 'gemini')).lower()
    if name == 'nvidia':
        return NvidiaProvider()
    return GeminiProvider()


def compute_local_fallback_embedding(text: str, dim: int = EMBEDDING_DIM) -> List[float]:
    """
    Deterministic, offline-capable 768-dim feature-hashed n-gram embedding.
    Used when external AI embedding APIs are unavailable or during offline tests.
    """
    vec = [0.0] * dim
    tokens = re.findall(r'[a-z0-9]+', (text or '').lower())
    if not tokens:
        return vec

    features = list(tokens)
    # Add word bigrams for better phrase-level semantics
    for i in range(len(tokens) - 1):
        features.append(f"{tokens[i]}_{tokens[i+1]}")

    for feat in features:
        digest = hashlib.blake2b(feat.encode('utf-8'), digest_size=8).digest()
        h = int.from_bytes(digest, 'little')
        idx = h % dim
        sign = 1.0 if ((h >> 16) & 1) == 0 else -1.0
        vec[idx] += sign

    norm = math.sqrt(sum(v * v for v in vec))
    if norm > 0:
        vec = [v / norm for v in vec]
    return vec


def _normalize_dim(vec: List[float], target_dim: int = EMBEDDING_DIM) -> List[float]:
    if not vec:
        return [0.0] * target_dim
    if len(vec) == target_dim:
        return vec
    if len(vec) > target_dim:
        sliced = vec[:target_dim]
        norm = math.sqrt(sum(v * v for v in sliced))
        return [v / norm for v in sliced] if norm > 0 else sliced
    return vec + [0.0] * (target_dim - len(vec))


def generate_text_embedding(text: str, provider_name: str = None, allow_remote: bool = True) -> Tuple[List[float], str]:
    """
    Generate a 768-dim normalized embedding using the configured AI provider,
    falling back to deterministic local embedding if remote APIs are unavailable.
    """
    if allow_remote:
        provider = get_ai_provider(provider_name)
        if getattr(provider, 'api_key', ''):
            try:
                vec = provider.generate_embedding(text)
                if vec and any(v != 0.0 for v in vec):
                    model_id = getattr(provider, 'embedding_model', 'remote-embedding')
                    return _normalize_dim(vec, EMBEDDING_DIM), model_id
            except Exception as e:
                logger.warning("Remote embedding failed, using local fallback: %s", str(e))

    return compute_local_fallback_embedding(text, EMBEDDING_DIM), 'local-ngram-768'


def build_idea_embedding_text(idea: Idea) -> str:
    keywords = ", ".join(idea.keywords) if isinstance(idea.keywords, list) else ""
    return (
        f"Domain: {idea.domain}. "
        f"Title: {idea.title}. "
        f"Problem: {idea.problem_statement}. "
        f"Solution: {idea.proposed_solution}. "
        f"Target Users: {idea.target_users}. "
        f"Keywords: {keywords}."
    )


def build_public_entity_embedding_text(entity: PublicEntity) -> str:
    return (
        f"Domain: {entity.domain}. "
        f"Industry: {entity.industry}. Sector: {entity.sector}. "
        f"Entity: {entity.entity_name}. "
        f"Description: {entity.description}"
    )


def upsert_idea_embedding(idea: Idea, allow_remote: bool = True) -> IdeaEmbedding:
    text = build_idea_embedding_text(idea)
    vec, model_id = generate_text_embedding(text, allow_remote=allow_remote)
    obj, _ = IdeaEmbedding.objects.update_or_create(
        idea=idea,
        defaults={'vector': vec, 'model_id': model_id}
    )
    return obj


def upsert_public_entity_embedding(entity: PublicEntity, allow_remote: bool = True) -> PublicEntityEmbedding:
    text = build_public_entity_embedding_text(entity)
    vec, model_id = generate_text_embedding(text, allow_remote=allow_remote)
    obj, _ = PublicEntityEmbedding.objects.update_or_create(
        entity=entity,
        defaults={'vector': vec, 'model_id': model_id}
    )
    return obj
