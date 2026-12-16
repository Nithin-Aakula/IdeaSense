import re
import math
from dataclasses import dataclass
from typing import List, Optional, Set
from django.db import connection
from pgvector.django import CosineDistance
from apps.ideas.models import Idea
from apps.public_intelligence.models import PublicEntity
from apps.matching.models import IdeaEmbedding, PublicEntityEmbedding
from services.embeddings.service import (
    upsert_idea_embedding,
    upsert_public_entity_embedding,
)

ELIGIBLE_PRIVATE_VISIBILITIES = ('PRIVATE_MATCHING', 'DISCOVERABLE_SUMMARY', 'PUBLIC')

STOPWORDS = {
    'a', 'an', 'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of',
    'with', 'by', 'from', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
    'this', 'that', 'these', 'those', 'it', 'its', 'as', 'into', 'via', 'using',
    'used', 'use', 'can', 'will', 'may', 'based', 'system', 'platform', 'solution',
    'startup', 'recognized', 'india', 'company', 'developing', 'actively', 'growth', 'stage'
}


def tokenize_meaningful(text: str) -> Set[str]:
    tokens = set(re.findall(r'[a-z0-9]{3,}', (text or '').lower()))
    return tokens - STOPWORDS


def cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return max(0.0, min(1.0, dot / (norm_a * norm_b)))


def lexical_overlap_score(query_tokens: Set[str], candidate_tokens: Set[str]) -> float:
    if not query_tokens or not candidate_tokens:
        return 0.0
    intersection = query_tokens & candidate_tokens
    # Recall-oriented overlap normalized by smaller set + Jaccard blend
    overlap_ratio = len(intersection) / min(len(query_tokens), len(candidate_tokens))
    jaccard = len(intersection) / len(query_tokens | candidate_tokens)
    return 0.65 * overlap_ratio + 0.35 * jaccard


@dataclass
class CandidateMatch:
    candidate_type: str  # 'PUBLIC_ENTITY' | 'PRIVATE_IDEA'
    public_entity: Optional[PublicEntity]
    private_idea: Optional[Idea]
    semantic_score: float
    lexical_score: float
    hybrid_score: float
    matched_terms: List[str]


def retrieve_hybrid_candidates(
    query_idea: Idea,
    top_k: int = 20,
    include_public: bool = True,
    include_private: bool = True,
    allow_remote_embeddings: bool = True,
) -> List[CandidateMatch]:
    """
    Retrieves candidate matches using hybrid dense vector + lexical search.
    Uses native pgvector CosineDistance on PostgreSQL and Python cosine similarity on SQLite.
    """
    query_emb_obj = getattr(query_idea, 'embedding', None)
    if query_emb_obj is None or not query_emb_obj.vector:
        query_emb_obj = upsert_idea_embedding(query_idea, allow_remote=allow_remote_embeddings)
    query_vec = list(query_emb_obj.vector)

    query_text = f"{query_idea.domain} {query_idea.title} {query_idea.problem_statement} {query_idea.proposed_solution}"
    query_tokens = tokenize_meaningful(query_text)
    if isinstance(query_idea.keywords, list):
        query_tokens |= tokenize_meaningful(" ".join(query_idea.keywords))

    candidates: List[CandidateMatch] = []

    if include_public:
        if connection.vendor == 'postgresql':
            pub_embs = (
                PublicEntityEmbedding.objects
                .select_related('entity')
                .exclude(vector__isnull=True)
                .annotate(distance=CosineDistance('vector', query_vec))
                .order_by('distance')[: max(top_k * 2, 30)]
            )
            for emb in pub_embs:
                entity = emb.entity
                sem_score = max(0.0, min(1.0, 1.0 - float(emb.distance)))
                cand_tokens = tokenize_meaningful(
                    f"{entity.domain} {entity.industry} {entity.sector} {entity.entity_name} {entity.description}"
                )
                lex_score = lexical_overlap_score(query_tokens, cand_tokens)
                hybrid = 0.65 * sem_score + 0.35 * lex_score
                candidates.append(CandidateMatch(
                    candidate_type='PUBLIC_ENTITY',
                    public_entity=entity,
                    private_idea=None,
                    semantic_score=sem_score,
                    lexical_score=lex_score,
                    hybrid_score=hybrid,
                    matched_terms=sorted(list(query_tokens & cand_tokens))[:8],
                ))
        else:
            # SQLite / portable path: compute over embedded public entities and/or lexical fallback
            pub_embs = {
                pe.entity_id: list(pe.vector)
                for pe in PublicEntityEmbedding.objects.all()
                if pe.vector
            }
            for entity in PublicEntity.objects.all()[:500]:
                cand_tokens = tokenize_meaningful(
                    f"{entity.domain} {entity.industry} {entity.sector} {entity.entity_name} {entity.description}"
                )
                lex_score = lexical_overlap_score(query_tokens, cand_tokens)
                vec = pub_embs.get(entity.id)
                if vec is None and lex_score > 0.05:
                    vec = list(upsert_public_entity_embedding(entity, allow_remote=allow_remote_embeddings).vector)
                sem_score = cosine_similarity(query_vec, vec) if vec else 0.0
                hybrid = 0.65 * sem_score + 0.35 * lex_score
                if hybrid > 0.05:
                    candidates.append(CandidateMatch(
                        candidate_type='PUBLIC_ENTITY',
                        public_entity=entity,
                        private_idea=None,
                        semantic_score=sem_score,
                        lexical_score=lex_score,
                        hybrid_score=hybrid,
                        matched_terms=sorted(list(query_tokens & cand_tokens))[:8],
                    ))

    if include_private:
        eligible_ideas_qs = (
            Idea.objects
            .filter(is_draft=False, visibility__in=ELIGIBLE_PRIVATE_VISIBILITIES)
            .exclude(owner=query_idea.owner)
            .exclude(id=query_idea.id)
        )

        if connection.vendor == 'postgresql':
            priv_embs = (
                IdeaEmbedding.objects
                .select_related('idea')
                .filter(idea__in=eligible_ideas_qs)
                .exclude(vector__isnull=True)
                .annotate(distance=CosineDistance('vector', query_vec))
                .order_by('distance')[: max(top_k * 2, 30)]
            )
            for emb in priv_embs:
                cand_idea = emb.idea
                sem_score = max(0.0, min(1.0, 1.0 - float(emb.distance)))
                cand_tokens = tokenize_meaningful(
                    f"{cand_idea.domain} {cand_idea.title} {cand_idea.problem_statement} {cand_idea.proposed_solution}"
                )
                lex_score = lexical_overlap_score(query_tokens, cand_tokens)
                hybrid = 0.65 * sem_score + 0.35 * lex_score
                candidates.append(CandidateMatch(
                    candidate_type='PRIVATE_IDEA',
                    public_entity=None,
                    private_idea=cand_idea,
                    semantic_score=sem_score,
                    lexical_score=lex_score,
                    hybrid_score=hybrid,
                    matched_terms=sorted(list(query_tokens & cand_tokens))[:8],
                ))
        else:
            priv_embs = {
                ie.idea_id: list(ie.vector)
                for ie in IdeaEmbedding.objects.filter(idea__in=eligible_ideas_qs)
                if ie.vector
            }
            for cand_idea in eligible_ideas_qs:
                cand_tokens = tokenize_meaningful(
                    f"{cand_idea.domain} {cand_idea.title} {cand_idea.problem_statement} {cand_idea.proposed_solution}"
                )
                lex_score = lexical_overlap_score(query_tokens, cand_tokens)
                vec = priv_embs.get(cand_idea.id)
                if vec is None:
                    vec = list(upsert_idea_embedding(cand_idea, allow_remote=allow_remote_embeddings).vector)
                sem_score = cosine_similarity(query_vec, vec)
                hybrid = 0.65 * sem_score + 0.35 * lex_score
                if hybrid > 0.05:
                    candidates.append(CandidateMatch(
                        candidate_type='PRIVATE_IDEA',
                        public_entity=None,
                        private_idea=cand_idea,
                        semantic_score=sem_score,
                        lexical_score=lex_score,
                        hybrid_score=hybrid,
                        matched_terms=sorted(list(query_tokens & cand_tokens))[:8],
                    ))

    candidates.sort(key=lambda c: c.hybrid_score, reverse=True)
    return candidates[:top_k]
