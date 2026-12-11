from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import User
from apps.students.models import StudentProfile
from apps.competition.models import Competition, CompetitionCategory, CompetitionRegistration
from apps.examinations.models import Examination, Question, AnswerOption, ExaminationAttempt
from apps.examinations.services import (
    create_examination_attempt,
    save_student_answer,
    submit_examination_attempt,
)
from apps.results.models import ExaminationResult
from apps.finale.models import Certificate


class ExaminationResultGenerationTests(TestCase):

    def setUp(self):
        now = timezone.now()

        self.user = User.objects.create_user(
            username="result_test_student",
            email="result_test@example.com",
            password="TestPassword123!",
        )

        self.student = StudentProfile.objects.create(
            user=self.user,
            registration_number="BRL-RESULT-TEST-001",
            school_name="Test School",
            class_level="Primary 3",
            competition_category=StudentProfile.CompetitionCategory.PRIMARY_JUNIOR,
            is_approved=True,
        )

        self.competition = Competition.objects.create(
            name="Result Generation Test Competition",
            slug="result-generation-test",
            description="Automated result generation test.",
            start_date=now - timedelta(hours=1),
            end_date=now + timedelta(days=2),
            status=Competition.Status.ACTIVE,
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

        self.examination = Examination.objects.create(
            competition_category=self.category,
            title="Automated Result Generation Examination",
            total_questions=40,
            duration_minutes=60,
            randomize_questions=True,
            randomize_options=True,
            is_published=True,
        )

        CompetitionRegistration.objects.create(
            student=self.student,
            competition=self.competition,
            category=self.category,
            status=CompetitionRegistration.Status.APPROVED,
        )

        for number in range(1, 41):
            question = Question.objects.create(
                category=self.category,
                question_text=f"Test question {number}?",
                difficulty=Question.Difficulty.EASY,
                marks=1,
                is_active=True,
            )

            AnswerOption.objects.create(
                question=question,
                option_text="Correct answer",
                option_label="A",
                is_correct=True,
            )

            AnswerOption.objects.create(
                question=question,
                option_text="Incorrect answer",
                option_label="B",
                is_correct=False,
            )

    def test_student_submission_generates_result_and_certificate(self):
        attempt = create_examination_attempt(
            self.examination.id,
            self.user,
        )

        self.assertEqual(
            attempt.status,
            ExaminationAttempt.Status.IN_PROGRESS,
        )

        self.assertEqual(attempt.attempt_questions.count(), 40)

        for attempt_question in attempt.attempt_questions.select_related(
            "question"
        ):
            correct_option = attempt_question.question.options.get(
                is_correct=True
            )

            save_student_answer(
                attempt_question.id,
                correct_option.id,
                self.user,
            )

        submitted_attempt = submit_examination_attempt(
            attempt.id,
            performed_by=self.user,
        )

        self.assertEqual(
            submitted_attempt.status,
            ExaminationAttempt.Status.GRADED,
        )

        result = ExaminationResult.objects.get(attempt=attempt)

        self.assertEqual(
            result.qualification_status,
            ExaminationResult.QualificationStatus.PASSED,
        )

        self.assertEqual(result.percentage, 100)
        self.assertIsNotNone(result.graded_at)

        self.assertTrue(
            Certificate.objects.filter(
                examination_result=result,
            ).exists()
        )
