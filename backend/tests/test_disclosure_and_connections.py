from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework import status
from apps.ideas.models import Idea
from apps.profiles.models import Profile
from apps.matching.models import MatchRecord
from apps.connections.models import ConnectionRequest
from apps.consent.models import ConsentRecord
from apps.audit.models import AuditEvent
from services.disclosure.policy import redact_identifying_tokens, build_policy_approved_summary


class DisclosureAndConnectionTests(TestCase):
    def setUp(self):
        self.user_a = User.objects.create_user(
            username='alice_founder', email='alice@secretdomain.io', password='ComplexPassword123!'
        )
        Profile.objects.create(user=self.user_a, display_name='Alice V.', broad_location='Bengaluru, India')

        self.user_b = User.objects.create_user(
            username='bob_researcher', email='bob@university.edu', password='ComplexPassword123!'
        )
        Profile.objects.create(user=self.user_b, display_name='Bob R.', broad_location='Pune, India')

        self.user_c = User.objects.create_user(
            username='charlie_outsider', email='charlie@outsider.org', password='ComplexPassword123!'
        )

        self.idea_a = Idea.objects.create(
            owner=self.user_a,
            title='Project Falcon Telemetry',
            problem_statement='Ambulances get stuck in dense urban traffic without signal priority.',
            proposed_solution='V2X mesh transponders triggering green-corridor traffic lights.',
            domain='Smart Mobility',
            development_stage='PROTOTYPE',
            visibility='PRIVATE_MATCHING',
            is_draft=False,
        )
        self.idea_b = Idea.objects.create(
            owner=self.user_b,
            title='GreenWave Ambulance Mesh',
            problem_statement='Emergency vehicles lose critical minutes at congested intersections.',
            proposed_solution='Edge IoT beacon network coordinating traffic signals dynamically.',
            domain='Smart Mobility',
            development_stage='CONCEPT',
            visibility='PRIVATE_MATCHING',
            is_draft=False,
        )

        self.match = MatchRecord.objects.create(
            query_idea=self.idea_b,
            candidate_type='PRIVATE_IDEA',
            candidate_idea=self.idea_a,
            score=0.78,
            band='HIGH',
            problem_overlap_score=0.72,
            solution_overlap_score=0.68,
            explanation='High conceptual alignment in Smart Mobility (shared focus: emergency, traffic).',
        )

    def test_deterministic_redaction_and_summary(self):
        raw = (
            "Contact alice_founder at alice@secretdomain.io or +91 9876543210 "
            "or https://secret.io about Project Falcon Telemetry (@alice_handle)."
        )
        cleaned = redact_identifying_tokens(raw, idea=self.idea_a)
        self.assertNotIn('alice@secretdomain.io', cleaned)
        self.assertNotIn('https://secret.io', cleaned)
        self.assertNotIn('9876543210', cleaned)
        self.assertNotIn('@alice_handle', cleaned)
        self.assertNotIn('Project Falcon Telemetry', cleaned)
        self.assertNotIn('alice_founder', cleaned)

        summary = build_policy_approved_summary(self.idea_a, "Overlap in Smart Mobility.")
        self.assertNotIn('Project Falcon Telemetry', summary)
        self.assertNotIn('alice_founder', summary)
        self.assertIn('Smart Mobility', summary)

    def test_mutual_consent_connection_and_collaboration_flow(self):
        # 1. Bob sends a connection request with intro containing an email (must be redacted)
        self.client.force_login(self.user_b)
        req_res = self.client.post(
            f'/api/connections/matches/{self.match.id}/request/',
            {
                'intro_message': 'Hi! Reach me at bob@university.edu to discuss GreenWave Ambulance Mesh.',
                'consent_scope': {
                    'share_display_name': True,
                    'share_email': False,
                    'share_broad_location': True,
                    'share_idea_title': True,
                    'share_problem_statement': False,
                    'share_proposed_solution': False,
                }
            },
            content_type='application/json',
        )
        self.assertEqual(req_res.status_code, status.HTTP_201_CREATED)
        conn_id = req_res.data['id']
        self.assertEqual(req_res.data['status'], 'PENDING')
        # Intro email & exact title must be redacted
        self.assertNotIn('bob@university.edu', req_res.data['intro_message'])
        self.assertNotIn('GreenWave Ambulance Mesh', req_res.data['intro_message'])
        # No disclosure while PENDING
        self.assertFalse(req_res.data['other_party_disclosure']['shared'])

        # Collaboration messages must be forbidden while PENDING
        msg_blocked = self.client.post(
            f'/api/connections/{conn_id}/messages/',
            {'body': 'Hello?'},
            content_type='application/json',
        )
        self.assertEqual(msg_blocked.status_code, status.HTTP_403_FORBIDDEN)

        # 2. Alice views her inbox (cannot see Bob's email or unshared fields yet)
        self.client.force_login(self.user_a)
        inbox_res = self.client.get('/api/connections/')
        self.assertEqual(inbox_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(inbox_res.data), 1)
        self.assertFalse(inbox_res.data[0]['other_party_disclosure']['shared'])

        # 3. Alice accepts and shares ONLY display_name + problem_statement (NOT email, NOT proposed_solution)
        acc_res = self.client.post(
            f'/api/connections/{conn_id}/respond/',
            {
                'action': 'ACCEPT',
                'consent_scope': {
                    'share_display_name': True,
                    'share_email': False,
                    'share_broad_location': True,
                    'share_idea_title': False,
                    'share_problem_statement': True,
                    'share_proposed_solution': False,
                }
            },
            content_type='application/json',
        )
        self.assertEqual(acc_res.status_code, status.HTTP_200_OK)
        self.assertEqual(acc_res.data['status'], 'ACCEPTED')

        # Alice sees Bob's consented fields (display_name, broad_location, idea_title) but NOT his email/solution
        bob_shared = acc_res.data['other_party_disclosure']['fields']
        self.assertEqual(bob_shared.get('display_name'), 'Bob R.')
        self.assertEqual(bob_shared.get('idea_title'), 'GreenWave Ambulance Mesh')
        self.assertNotIn('email', bob_shared)
        self.assertNotIn('proposed_solution', bob_shared)

        # 4. Bob checks connection and sees Alice's consented fields (display_name, problem_statement)
        self.client.force_login(self.user_b)
        bob_list = self.client.get('/api/connections/')
        alice_shared = bob_list.data[0]['other_party_disclosure']['fields']
        self.assertEqual(alice_shared.get('display_name'), 'Alice V.')
        self.assertIn('Ambulances get stuck', alice_shared.get('problem_statement', ''))
        self.assertNotIn('email', alice_shared)
        self.assertNotIn('idea_title', alice_shared)
        self.assertNotIn('proposed_solution', alice_shared)

        # 5. Collaboration messages now work for Alice & Bob, but NOT Charlie
        msg_ok = self.client.post(
            f'/api/connections/{conn_id}/messages/',
            {'body': 'Great to connect! Let us discuss problem overlap.'},
            content_type='application/json',
        )
        self.assertEqual(msg_ok.status_code, status.HTTP_201_CREATED)

        self.client.force_login(self.user_c)
        charlie_blocked = self.client.get(f'/api/connections/{conn_id}/messages/')
        self.assertEqual(charlie_blocked.status_code, status.HTTP_403_FORBIDDEN)

        # Verify audit events were logged
        self.assertTrue(AuditEvent.objects.filter(action='CONNECTION_REQUEST_SENT', resource_id=conn_id).exists())
        self.assertTrue(AuditEvent.objects.filter(action='CONNECTION_ACCEPTED', resource_id=conn_id).exists())
