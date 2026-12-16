from dataclasses import dataclass
from typing import List
from apps.ideas.models import Idea
from services.retrieval.hybrid import CandidateMatch, tokenize_meaningful, lexical_overlap_score

MIN_MATCH_THRESHOLD = 0.22


@dataclass
class RankedMatch:
    candidate: CandidateMatch
    final_score: float
    band: str  # 'HIGH' | 'MODERATE' | 'LOW'
    problem_overlap_score: float
    solution_overlap_score: float
    explanation: str


def calibrate_band(score: float) -> str:
    if score >= 0.65:
        return 'HIGH'
    if score >= 0.40:
        return 'MODERATE'
    return 'LOW'


def rerank_candidates(query_idea: Idea, candidates: List[CandidateMatch]) -> List[RankedMatch]:
    """
    Reranks retrieved candidates across problem alignment and solution alignment,
    calibrates similarity into bands (LOW, MODERATE, HIGH), and produces safe
    thematic explanations without leaking raw private idea text.
    """
    query_prob_tokens = tokenize_meaningful(f"{query_idea.domain} {query_idea.problem_statement} {query_idea.target_users}")
    query_sol_tokens = tokenize_meaningful(f"{query_idea.proposed_solution} {query_idea.title}")

    ranked: List[RankedMatch] = []

    for cand in candidates:
        if cand.candidate_type == 'PUBLIC_ENTITY' and cand.public_entity is not None:
            ent = cand.public_entity
            cand_prob_tokens = tokenize_meaningful(f"{ent.domain} {ent.industry} {ent.description}")
            cand_sol_tokens = tokenize_meaningful(f"{ent.sector} {ent.description}")
            domain_label = ent.domain or ent.industry or "Innovation"
        elif cand.candidate_type == 'PRIVATE_IDEA' and cand.private_idea is not None:
            other = cand.private_idea
            cand_prob_tokens = tokenize_meaningful(f"{other.domain} {other.problem_statement} {other.target_users}")
            cand_sol_tokens = tokenize_meaningful(f"{other.proposed_solution}")
            domain_label = other.domain or "Community Innovation"
        else:
            continue

        prob_score = lexical_overlap_score(query_prob_tokens, cand_prob_tokens)
        sol_score = lexical_overlap_score(query_sol_tokens, cand_sol_tokens)

        # Reranked blend: hybrid retrieval + multi-dimensional problem/solution alignment
        final_score = min(1.0, (0.65 * cand.hybrid_score) + (0.20 * prob_score) + (0.15 * sol_score))

        if final_score < MIN_MATCH_THRESHOLD:
            continue

        band = calibrate_band(final_score)

        # Build safe thematic explanation (never includes candidate raw title or owner identity for private ideas)
        if cand.matched_terms:
            themes = ", ".join(cand.matched_terms[:4])
            explanation = (
                f"{band.title()} conceptual alignment in {domain_label} "
                f"(shared thematic focus around: {themes})."
            )
        else:
            explanation = (
                f"{band.title()} conceptual alignment detected within the {domain_label} space."
            )

        ranked.append(RankedMatch(
            candidate=cand,
            final_score=round(final_score, 4),
            band=band,
            problem_overlap_score=round(prob_score, 4),
            solution_overlap_score=round(sol_score, 4),
            explanation=explanation,
        ))

    ranked.sort(key=lambda r: r.final_score, reverse=True)
    return ranked
