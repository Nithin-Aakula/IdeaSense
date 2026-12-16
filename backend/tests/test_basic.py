from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from django.contrib.auth.models import User
from apps.ideas.models import Idea, IdeaVersion

class HealthCheckAndIdeaTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testinnovator',
            email='test@example.com',
            password='ComplexPassword123!'
        )

    def test_health_check_endpoint(self):
        url = reverse('health-check')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'healthy')
        self.assertEqual(response.data['service'], 'Idea Sense API')

    def test_idea_lifecycle_and_versioning(self):
        self.client.force_login(self.user)
        idea_data = {
            'title': 'Smart Crash Prevention Helmet',
            'problem_statement': 'Two-wheeler riders lack instant emergency alert triggers during falls.',
            'proposed_solution': 'IoT sensors detecting rapid deceleration and dispatching GPS coordinates via mesh/cellular.',
            'target_users': 'Daily motorcycle commuters and delivery fleets.',
            'domain': 'Health & Safety Tech',
            'development_stage': 'CONCEPT',
            'visibility': 'PRIVATE_MATCHING',
            'is_draft': False
        }
        url = '/api/ideas/'
        response = self.client.post(url, idea_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['title'], idea_data['title'])
        idea_id = response.data['id']

        # Verify initial version snapshot creation
        self.assertEqual(IdeaVersion.objects.filter(idea_id=idea_id).count(), 1)
        initial_version = IdeaVersion.objects.get(idea_id=idea_id, version_number=1)
        self.assertEqual(initial_version.content_snapshot['title'], idea_data['title'])

        # Update idea and verify version 2 snapshot
        update_data = dict(idea_data)
        update_data['title'] = 'Smart Crash Prevention & SOS Helmet v2'
        update_res = self.client.put(f'/api/ideas/{idea_id}/', update_data, content_type='application/json')
        self.assertEqual(update_res.status_code, status.HTTP_200_OK)
        self.assertEqual(IdeaVersion.objects.filter(idea_id=idea_id).count(), 2)
