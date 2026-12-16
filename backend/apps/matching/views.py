from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.ideas.models import Idea
from apps.audit.models import AuditEvent
from services.retrieval.hybrid import retrieve_hybrid_candidates
from services.reranking.reranker import rerank_candidates
from .models import MatchRecord
from .serializers import MatchRecordSerializer


class SearchMatchesView(APIView):
    """
    Runs hybrid semantic + lexical matching for an owned Idea against
    public innovation records and eligible private community ideas.
    """
    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = 'match_search'

    def post(self, request, idea_id):
        idea = get_object_or_404(Idea, id=idea_id, owner=request.user)
        top_k = min(int(request.data.get('top_k', 15)), 50)
        include_public = bool(request.data.get('include_public', True))
        include_private = bool(request.data.get('include_private', True))

        candidates = retrieve_hybrid_candidates(
            query_idea=idea,
            top_k=top_k * 2,
            include_public=include_public,
            include_private=include_private,
            allow_remote_embeddings=bool(request.data.get('allow_remote', True)),
        )
        ranked_matches = rerank_candidates(query_idea=idea, candidates=candidates)[:top_k]

        # Replace previous matches for this query idea with fresh results
        MatchRecord.objects.filter(query_idea=idea).delete()
        created_records = []
        for rm in ranked_matches:
            rec = MatchRecord.objects.create(
                query_idea=idea,
                candidate_type=rm.candidate.candidate_type,
                candidate_public_entity=rm.candidate.public_entity,
                candidate_idea=rm.candidate.private_idea,
                score=rm.final_score,
                band=rm.band,
                problem_overlap_score=rm.problem_overlap_score,
                solution_overlap_score=rm.solution_overlap_score,
                explanation=rm.explanation,
            )
            created_records.append(rec)

        AuditEvent.objects.create(
            actor=request.user,
            action='MATCH_SEARCH_EXECUTED',
            resource_type='IDEA',
            resource_id=str(idea.id),
            metadata={
                'matches_found': len(created_records),
                'include_public': include_public,
                'include_private': include_private,
            }
        )

        serializer = MatchRecordSerializer(created_records, many=True)
        return Response({
            'idea_id': str(idea.id),
            'match_count': len(created_records),
            'matches': serializer.data,
        }, status=status.HTTP_200_OK)


class IdeaMatchListView(generics.ListAPIView):
    """Returns persisted match records for an idea owned by the authenticated user."""
    serializer_class = MatchRecordSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        idea_id = self.kwargs['idea_id']
        idea = get_object_or_404(Idea, id=idea_id, owner=self.request.user)
        return MatchRecord.objects.filter(query_idea=idea).select_related(
            'candidate_public_entity', 'candidate_idea'
        )
