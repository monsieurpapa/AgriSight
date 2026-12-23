"""
Crashes found by scripts/fuzz_api.py, one test each.

Every request here used to answer 500. Bad input must answer 400 (or 404).
"""
from datetime import datetime, timezone
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.gis.geos import MultiPolygon, Polygon
from django.test import TestCase
from rest_framework.test import APIClient

from apps.geospatial.models import Region
from apps.ml_models.models import MLModel, ModelPrediction, ModelTrainingJob
from apps.organizations.models import Organization
from apps.satellite_processing.models import BatchJob

User = get_user_model()


class FuzzTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(
            username='fuzz-admin', email='fuzz-admin@example.com', password='x', user_type='admin')
        cls.officer = User.objects.create_user(
            username='fuzz-officer', email='fuzz-officer@example.com', password='x', user_type='humanitarian')

    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(self.admin)


class NumericParameterTests(FuzzTestCase):
    def test_non_numeric_and_out_of_range_parameters_answer_400(self):
        for url in (
            '/api/v1/analytics/stress-events/summary/?days=abc',
            '/api/v1/analytics/stress-events/summary/?region_id=abc',
            '/api/v1/analytics/conflict-events/summary/?days=99999999999',
            '/api/v1/analytics/conflict-events/summary/?region_id=[]',
            '/api/v1/api-keys/usage-stats/?days=abc',
            '/api/v1/reports-alerts/alerts/recent/?limit=abc',
            '/api/v1/reports-alerts/alerts/recent/?limit=-1',
            '/api/v1/satellite-processing/trend-analysis/?days=abc',
            '/api/v1/satellite-processing/trend-analysis/?region_id=abc',
            '/api/v1/satellite-processing/vegetation/1/?days=abc',
        ):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 400)

    def test_valid_and_missing_parameters_still_work(self):
        for url in (
            '/api/v1/analytics/stress-events/summary/',
            '/api/v1/analytics/stress-events/summary/?days=7',
            '/api/v1/analytics/conflict-events/summary/?days=',
            '/api/v1/api-keys/usage-stats/?days=90',
            '/api/v1/reports-alerts/alerts/recent/?limit=5',
            '/api/v1/satellite-processing/trend-analysis/?days=365',
        ):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_region_id_of_the_wrong_type_in_a_body_answers_400(self):
        self.client.force_authenticate(self.officer)
        response = self.client.post(
            '/api/v1/satellite-processing/trend-analysis/', {'region_id': {'a': 1}}, format='json')
        self.assertEqual(response.status_code, 400)


class UnstorableValueTests(FuzzTestCase):
    def test_nul_character_in_a_json_field_answers_400(self):
        response = self.client.post('/api/v1/geospatial/crops/', {
            'name': 'Manioc', 'scientific_name': 'Manihot esculenta', 'crop_type': 'root',
            'typical_growing_season': {'a\x00': 1},
        }, format='json')
        self.assertEqual(response.status_code, 400)

    def test_region_properties_that_are_not_an_object_answer_400(self):
        response = self.client.post(
            '/api/v1/geospatial/regions/', {'type': 'Feature', 'properties': 'x'}, format='json')
        self.assertEqual(response.status_code, 400)


class SocialLoginTests(FuzzTestCase):
    def test_unconfigured_provider_answers_404(self):
        self.client.force_authenticate(None)
        for provider in ('google', 'facebook', 'github'):
            with self.subTest(provider=provider):
                response = self.client.post(f'/api/auth/{provider}/', {'access_token': 'x'}, format='json')
                self.assertEqual(response.status_code, 404)


class MLModelApiTests(FuzzTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.model = MLModel.objects.create(
            name='Stress v1', model_type='stress_detection', algorithm='random_forest', created_by=cls.admin)
        cls.job = ModelTrainingJob.objects.create(model=cls.model)
        cls.prediction = ModelPrediction.objects.create(
            model=cls.model, input_features={}, prediction_result={}, model_version='1')
        cls.urls = [
            '/api/v1/ml-models/models/',
            f'/api/v1/ml-models/models/{cls.model.pk}/',
            f'/api/v1/ml-models/models/{cls.model.pk}/performance/',
            f'/api/v1/ml-models/feature-importance/{cls.model.pk}/',
            '/api/v1/ml-models/training-jobs/',
            f'/api/v1/ml-models/training-jobs/{cls.job.pk}/',
            f'/api/v1/ml-models/training-jobs/{cls.job.pk}/status/',
            '/api/v1/ml-models/predictions/',
            f'/api/v1/ml-models/predictions/{cls.prediction.pk}/',
        ]

    def test_every_read_endpoint_answers(self):
        for url in self.urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_other_users_cannot_see_or_change_models(self):
        self.client.force_authenticate(self.officer)
        for url in self.urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                if response.status_code == 200:
                    self.assertEqual(response.json()['count'], 0)
                else:
                    self.assertIn(response.status_code, (403, 404))
        detail = f'/api/v1/ml-models/models/{self.model.pk}/'
        self.assertEqual(self.client.delete(detail).status_code, 403)
        self.assertEqual(self.client.patch(detail, {'name': 'x'}, format='json').status_code, 403)
        self.assertEqual(self.client.post('/api/v1/ml-models/models/', {}, format='json').status_code, 403)

    def test_organization_members_see_models_for_their_regions(self):
        organization = Organization.objects.create(name='Fuzz NGO')
        self.officer.organization = organization
        self.officer.save()
        region = Region.objects.create(
            name='Masisi', code='FZ1', area_hectares=1, country='CD',
            geometry=MultiPolygon(Polygon(((28, -1), (28, -2), (29, -2), (28, -1))), srid=4326))
        region.organizations.add(organization)
        self.model.applicable_regions.add(region)
        self.client.force_authenticate(self.officer)
        self.assertEqual(self.client.get(self.urls[0]).json()['count'], 1)

    def test_compare_models_rejects_values_that_are_not_ids(self):
        for ids in (['a', 'b'], '-1', [False, [1]], [self.model.pk]):
            with self.subTest(ids=ids):
                response = self.client.post(
                    '/api/v1/ml-models/compare-models/', {'model_ids': ids}, format='json')
                self.assertEqual(response.status_code, 400)


class BatchJobAccessTests(FuzzTestCase):
    """Batch jobs follow the organization boundary (docs/SECURITY.md, section 4)."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.organization = Organization.objects.create(name='Batch NGO')
        cls.officer.organization = cls.organization
        cls.officer.save()
        cls.region = Region.objects.create(
            name='Djugu', code='BJ1', area_hectares=1, country='CD',
            geometry=MultiPolygon(Polygon(((30, 1), (30, 2), (31, 2), (30, 1))), srid=4326))
        cls.job = BatchJob.objects.create(
            region=cls.region, request_id='job-1', bbox=[30, 1, 31, 2],
            time_range_start=datetime(2026, 1, 1, tzinfo=timezone.utc),
            time_range_end=datetime(2026, 1, 31, tzinfo=timezone.utc))
        cls.payload = {'region_id': cls.region.pk, 'start_date': '2026-01-01', 'end_date': '2026-01-31'}

    def answers(self):
        base = '/api/v1/satellite-processing/batch'
        with patch('apps.satellite_processing.views.trigger_batch_processing') as task:
            task.delay.return_value.id = 'task-1'
            started = self.client.post(f'{base}/process/', self.payload, format='json').status_code
            self.assertEqual(task.delay.called, started == 200)
        return (
            started,
            self.client.get(f'{base}/region/{self.region.pk}/').status_code,
            self.client.get(f'{base}/status/job-1/').status_code,
        )

    def test_other_organizations_are_refused(self):
        self.client.force_authenticate(self.officer)
        self.assertEqual(self.answers(), (403, 403, 404))

    def test_organization_with_access_and_admin_are_allowed(self):
        self.region.organizations.add(self.organization)
        self.client.force_authenticate(self.officer)
        self.assertEqual(self.answers(), (200, 200, 200))
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.answers(), (200, 200, 200))
