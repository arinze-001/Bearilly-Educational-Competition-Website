
from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.competition.models import (
    Competition,
    CompetitionCategory,
    Subject,
)
from apps.examinations.models import Examination


class AdminExaminationAPITests(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.student = User.objects.create_user(
            username="admin_test_student",
            email="adminstudent@example.com",
            password="TestPassword123!",
            role=User.Role.STUDENT,
        )

        self.admin = User.objects.create_user(
            username="admin_test_user",
            email="admin@example.com",
            password="TestPassword123!",
            role=User.Role.ADMIN,
        )

        now = timezone.now()

        self.competition = Competition.objects.create(
            name="BEARILLY Admin Test",
            slug="bearilly-admin-test",
            description="Administrator API test.",
            start_date=now + timedelta(days=10),
            end_date=now + timedelta(days=20),
            registration_start=now - timedelta(days=2),
            registration_end=now + timedelta(days=5),
            status=Competition.Status.REGISTRATION_OPEN,
            is_published=True,
        )

        self.category = CompetitionCategory.objects.create(
            competition=self.competition,
            level=CompetitionCategory.Level.PRIMARY_JUNIOR,
            minimum_questions=40,
            examination_duration_minutes=60,
            pass_mark_percentage=50,
            is_active=True,
        )

        self.subject = Subject.objects.create(
            competition=self.competition,
            name="Mathematics",
            slug="mathematics",
            description="Mathematics test subject.",
            is_active=True,
        )

        self.subject.available_categories.add(self.category)

        self.examination = Examination.objects.create(
            competition_category=self.category,
            subject=self.subject,
            title="Administrator Test Examination",
            description="Test examination.",
            total_questions=40,
            duration_minutes=60,
            is_published=False,
        )

    def authenticate_admin(self):
        self.client.force_authenticate(user=self.admin)

    def test_admin_examination_list_requires_authentication(self):
        response = self.client.get(
            "/api/v1/examinations/admin/examinations/"
        )

        self.assertEqual(response.status_code, 401)

    def test_student_cannot_access_admin_examinations(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.get(
            "/api/v1/examinations/admin/examinations/"
        )

        self.assertEqual(response.status_code, 403)

    def test_admin_can_list_examinations(self):
        self.authenticate_admin()

        response = self.client.get(
            "/api/v1/examinations/admin/examinations/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            response.data[0]["title"],
            self.examination.title,
        )

    def test_admin_can_create_examination(self):
        self.authenticate_admin()

        response = self.client.post(
            "/api/v1/examinations/admin/examinations/",
            {
                "title": "New Mathematics Examination",
                "description": "Created through the admin API.",
                "competition_category": self.category.id,
                "subject": self.subject.id,
                "total_questions": 40,
                "duration_minutes": 60,
                "randomize_questions": True,
                "randomize_options": True,
                "is_published": False,
                "answer_release_delay_hours": 24,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            201,
            response.data,
        )

        created_examination = Examination.objects.get(
            title="New Mathematics Examination"
        )

        self.assertEqual(
            created_examination.subject,
            self.subject,
        )

    def test_admin_can_create_question_and_options(self):
        self.authenticate_admin()

        question_response = self.client.post(
            "/api/v1/examinations/admin/questions/",
            {
                "category": self.category.id,
                "subject": self.subject.id,
                "question_text": "What is 2 + 2?",
                "explanation": "Two plus two equals four.",
                "difficulty": "EASY",
                "marks": 1,
                "is_active": True,
            },
            format="json",
        )

        self.assertEqual(
            question_response.status_code,
            201,
            question_response.data,
        )

        question_id = question_response.data["id"]

        first_option = self.client.post(
            "/api/v1/examinations/admin/options/",
            {
                "question": question_id,
                "option_label": "A",
                "option_text": "Four",
                "is_correct": True,
            },
            format="json",
        )

        self.assertEqual(
            first_option.status_code,
            201,
            first_option.data,
        )

        second_option = self.client.post(
            "/api/v1/examinations/admin/options/",
            {
                "question": question_id,
                "option_label": "B",
                "option_text": "Five",
                "is_correct": False,
            },
            format="json",
        )

        self.assertEqual(
            second_option.status_code,
            201,
            second_option.data,
        )

    def test_admin_can_list_question_bank(self):
        self.authenticate_admin()

        response = self.client.get(
            "/api/v1/examinations/admin/questions/"
        )

        self.assertEqual(response.status_code, 200)

    def test_student_cannot_access_question_bank(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.get(
            "/api/v1/examinations/admin/questions/"
        )

        self.assertEqual(response.status_code, 403)

    def test_admin_can_monitor_examination_attempts(self):
        self.authenticate_admin()

        response = self.client.get(
            "/api/v1/examinations/admin/attempts/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 0)
