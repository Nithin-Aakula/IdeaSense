from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework import status
from apps.ideas.models import Idea
from apps.public_intelligence.models import PublicEntity
from apps.matching.models import IdeaEmbedding, PublicEntityEmbedding, MatchRecord
from apps.audit.models import AuditEvent
from services.embeddings.service import (
    upsert_idea_embedding,
    upsert_public_entity_embedding,
    EMBEDDING_DIM,
)
from services.retrieval.hybrid import cosine_similarity, retrieve_hybrid_candidates
from services.reranking.reranker import rerank_candidates, calibrate_band


class SemanticMatchingTests(TestCase):
    def setUp(self):
        self.user_a = User.objects.create_user(
            username='innovator_a', email='a@example.com', password='ComplexPassword123!'
        )
        self.user_b = User.objects.create_user(
            username='innovator_b', email='b@example.com', password='ComplexPassword123!'
        )

        # Related private idea by User A
        self.idea_a = Idea.objects.create(
            owner=self.user_a,
            title='SECRET_TITLE_SMART_HELMET_SOS',
            problem_statement='Motorcycle riders face delayed emergency response after road accidents.',
            proposed_solution='Helmet-mounted accelerometer and gyroscope sensors trigger automated GPS SOS alerts.',
            target_users='Two-wheeler commuters',
            domain='Smart Mobility & Safety',
            keywords=['helmet', 'accident', 'emergency', 'telemetry', 'gps'],
            development_stage='PROTOTYPE',
            visibility='PRIVATE_MATCHING',
            is_draft=False,
        )

        # Unrelated private idea by User A
        self.unrelated_idea_a = Idea.objects.create(
            owner=self.user_a,
            title='Hydroponic Vertical Lettuce Farm',
            problem_statement='Urban supermarkets lack fresh leafy greens with low water usage.',
            proposed_solution='Automated indoor hydroponic towers with LED spectrum control.',
            target_users='Grocery chains',
            domain='AgriTech',
            keywords=['hydroponics', 'agriculture', 'lettuce'],
            development_stage='CONCEPT',
            visibility='PRIVATE_MATCHING',
            is_draft=False,
        )

        # Draft idea by User A (must NEVER be matched)
        self.draft_idea_a = Idea.objects.create(
            owner=self.user_a,
            title='DRAFT_HELMET_SECRET',
            problem_statement='Motorcycle accident detection helmet with GPS SOS alert.',
            proposed_solution='Crash sensor helmet.',
            domain='Smart Mobility & Safety',
            visibility='PRIVATE_MATCHING',
            is_draft=True,
        )

        # Query idea by User B (similar to self.idea_a)
        self.idea_b = Idea.objects.create(
            owner=self.user_b,
            title='CrashGuard Two-Wheeler Alert',
            problem_statement='Two-wheeler riders need automatic crash detection and emergency ambulance alerts.',
            proposed_solution='Wearable helmet impact sensor dispatching GPS coordinates to emergency contacts.',
            target_users='Motorcyclists and delivery riders',
            domain='Smart Mobility & Safety',
            keywords=['helmet', 'crash', 'emergency', 'gps'],
            development_stage='CONCEPT',
            visibility='PRIVATE_MATCHING',
            is_draft=False,
        )

        # Public entities: one related, one unrelated
        self.pub_related = PublicEntity.objects.create(
            entity_name='SafeRide Telemetry Pvt Ltd',
            entity_type='STARTUP',
            domain='Smart Mobility & Safety',
            industry='Automotive',
            sector='Road Safety IoT',
            stage='VALIDATION',
            city='Pune',
            state='Maharashtra',
            country='India',
            description='Building smart helmet impact sensors and automated emergency SOS dispatch for two-wheeler riders.',
            source_name='DPIIT India Startup Database',
            source_url='https://startupindia.gov.in',
        )
        self.pub_unrelated = PublicEntity.objects.create(
            entity_name='Quantum Ledger FinTech',
            entity_type='STARTUP',
            domain='FinTech',
            industry='Finance',
            sector='Cross-border Payments',
            stage='SCALING',
            city='Mumbai',
            state='Maharashtra',
            country='India',
            description='Blockchain settlement rails for international B2B invoices.',
            source_name='DPIIT India Startup Database',
            source_url='https://startupindia.gov.in',
        )

    def test_embedding_generation_and_similarity(self):
        emb_a = upsert_idea_embedding(self.idea_a, allow_remote=False)
        emb_b = upsert_idea_embedding(self.idea_b, allow_remote=False)
        emb_unrel = upsert_idea_embedding(self.unrelated_idea_a, allow_remote=False)

        self.assertEqual(len(emb_a.vector), EMBEDDING_DIM)
        self.assertEqual(len(emb_b.vector), EMBEDDING_DIM)

        sim_related = cosine_similarity(emb_a.vector, emb_b.vector)
        sim_unrelated = cosine_similarity(emb_a.vector, emb_unrel.vector)
        self.assertGreater(sim_related, sim_unrelated)

    def test_hybrid_retrieval_precision_and_draft_exclusion(self):
        upsert_public_entity_embedding(self.pub_related, allow_remote=False)
        upsert_public_entity_embedding(self.pub_unrelated, allow_remote=False)

        candidates = retrieve_hybrid_candidates(
            self.idea_b, top_k=10, allow_remote_embeddings=False
        )
        ranked = rerank_candidates(self.idea_b, candidates)

        self.assertTrue(len(ranked) >= 2)
        matched_private_ids = [
            r.candidate.private_idea.id
            for r in ranked
            if r.candidate.candidate_type == 'PRIVATE_IDEA'
        ]
        matched_public_ids = [
            r.candidate.public_entity.id
            for r in ranked
            if r.candidate.candidate_type == 'PUBLIC_ENTITY'
        ]

        # Related private & public ideas must be retrieved
        self.assertIn(self.idea_a.id, matched_private_ids)
        self.assertIn(self.pub_related.id, matched_public_ids)

        # Drafts and unrelated items must NOT be surfaced
        self.assertNotIn(self.draft_idea_a.id, matched_private_ids)
        self.assertNotIn(self.unrelated_idea_a.id, matched_private_ids)
        self.assertNotIn(self.pub_unrelated.id, matched_public_ids)

    def test_matching_api_privacy_isolation_and_audit(self):
        self.client.force_login(self.user_b)
        res = self.client.post(
            f'/api/matching/ideas/{self.idea_b.id}/search/',
            {'allow_remote': False, 'top_k': 10},
            content_type='application/json'
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(res.data['match_count'], 2)

        # Verify strict privacy: raw title and owner of User A's private idea NEVER leak
        raw_json = str(res.data)
        self.assertNotIn('SECRET_TITLE_SMART_HELMET_SOS', raw_json)
        self.assertNotIn('innovator_a', raw_json)
        self.assertNotIn('Motorcycle riders face delayed', raw_json)

        # Verify AuditEvent was recorded
        self.assertTrue(
            AuditEvent.objects.filter(
                actor=self.user_b,
                action='MATCH_SEARCH_EXECUTED',
                resource_id=str(self.idea_b.id)
            ).exists()
        )

        # Verify GET /matches/ returns persisted records
        list_res = self.client.get(f'/api/matching/ideas/{self.idea_b.id}/matches/')
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_res.data), res.data['match_count'])

    def test_band_calibration(self):
        self.assertEqual(calibrate_band(0.75), 'HIGH')
        self.assertEqual(calibrate_band(0.50), 'MODERATE')
        self.assertEqual(calibrate_band(0.30), 'LOW')
