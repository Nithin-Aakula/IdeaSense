import logging
from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework import status
from config.logging import scrub_sensitive_text, SensitiveDataScrubbingFilter
from apps.ideas.models import Idea
from apps.matching.models import MatchRecord
from apps.audit.models import AbuseReport, UserBlock, AuditEvent
from services.storage.attachments import PrivateAttachmentStorage


class SecurityAndHardeningTests(TestCase):
    def setUp(self):
        self.user_a = User.objects.create_user(
            username='owner_a', email='owner_a@example.com', password='ComplexPassword123!'
        )
        self.user_b = User.objects.create_user(
            username='intruder_b', email='intruder_b@example.com', password='ComplexPassword123!'
        )
        self.idea_a = Idea.objects.create(
            owner=self.user_a,
            title='Confidential Battery Chemistry',
            problem_statement='Lithium degradation in extreme heat.',
            proposed_solution='Solid electrolyte doping formula X9.',
            domain='CleanTech',
            visibility='PRIVATE_MATCHING',
            is_draft=False,
        )
        self.idea_b = Idea.objects.create(
            owner=self.user_b,
            title='Thermal Battery Management',
            problem_statement='Overheating batteries in EVs.',
            proposed_solution='Phase-change cooling jacket.',
            domain='CleanTech',
            visibility='PRIVATE_MATCHING',
            is_draft=False,
        )
        self.match = MatchRecord.objects.create(
            query_idea=self.idea_b,
            candidate_type='PRIVATE_IDEA',
            candidate_idea=self.idea_a,
            score=0.65,
            band='HIGH',
            explanation='CleanTech alignment.',
        )

    def test_log_scrubbing_filter(self):
        raw_log = (
            "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9 "
            "GEMINI=AQ.Ab8RN6Le_eLoC3TdhG2vInemx NVIDIA=nvapi-ttffO7u82FyCQJfLkY0 "
            "user=alice@secret.io problem_statement='Secret formula'"
        )
        scrubbed = scrub_sensitive_text(raw_log)
        self.assertNotIn('eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9', scrubbed)
        self.assertNotIn('AQ.Ab8RN6Le_eLoC3TdhG2vInemx', scrubbed)
        self.assertNotIn('nvapi-ttffO7u82FyCQJfLkY0', scrubbed)
        self.assertNotIn('alice@secret.io', scrubbed)
        self.assertIn('[REDACTED_TOKEN]', scrubbed)
        self.assertIn('[REDACTED_EMAIL]', scrubbed)

        record = logging.LogRecord('test', logging.INFO, '', 1, raw_log, None, None)
        SensitiveDataScrubbingFilter().filter(record)
        self.assertNotIn('alice@secret.io', record.msg)

    def test_cross_user_idea_isolation(self):
        self.client.force_login(self.user_b)
        # User B must not be able to retrieve, update, delete, or run match search on User A's idea
        self.assertEqual(self.client.get(f'/api/ideas/{self.idea_a.id}/').status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(
            self.client.patch(f'/api/ideas/{self.idea_a.id}/', {'title': 'Hacked'}, content_type='application/json').status_code,
            status.HTTP_404_NOT_FOUND
        )
        self.assertEqual(self.client.delete(f'/api/ideas/{self.idea_a.id}/').status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(
            self.client.post(f'/api/matching/ideas/{self.idea_a.id}/search/', {}, content_type='application/json').status_code,
            status.HTTP_404_NOT_FOUND
        )

    def test_abuse_report_and_user_block_enforcement(self):
        self.client.force_login(self.user_a)
        # User A blocks User B
        block_res = self.client.post(
            '/api/audit/blocks/',
            {'blocked_user': self.user_b.id},
            content_type='application/json',
        )
        self.assertEqual(block_res.status_code, status.HTTP_201_CREATED)
        self.assertTrue(UserBlock.objects.filter(blocker=self.user_a, blocked_user=self.user_b).exists())

        # User B attempts to send a connection request on the match -> must be 403 Forbidden
        self.client.force_login(self.user_b)
        conn_res = self.client.post(
            f'/api/connections/matches/{self.match.id}/request/',
            {'intro_message': 'Trying to contact despite block'},
            content_type='application/json',
        )
        self.assertEqual(conn_res.status_code, status.HTTP_403_FORBIDDEN)

        # User B files an abuse/inaccurate match report
        rep_res = self.client.post(
            '/api/audit/reports/',
            {
                'target_type': 'MATCH',
                'target_id': str(self.match.id),
                'reason': 'INACCURATE_MATCH',
                'details': 'Not relevant to my concept.',
            },
            content_type='application/json',
        )
        self.assertEqual(rep_res.status_code, status.HTTP_201_CREATED)
        self.assertTrue(AbuseReport.objects.filter(reporter=self.user_b, target_id=str(self.match.id)).exists())
        self.assertTrue(AuditEvent.objects.filter(actor=self.user_b, action='ABUSE_REPORT_FILED').exists())

    def test_attachment_validation_guards(self):
        storage = PrivateAttachmentStorage()
        storage.validate_filename('diagram.png', 1024 * 100)
        with self.assertRaises(ValueError):
            storage.validate_filename('malware.exe', 1024)
        with self.assertRaises(ValueError):
            storage.validate_filename('huge.pdf', 10 * 1024 * 1024)
