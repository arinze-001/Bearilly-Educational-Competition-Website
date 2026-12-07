
from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import User
from apps.students.models import StudentProfile
from apps.competition.models import (
    Competition,
    CompetitionCategory,
    CompetitionRegistration,
)
from apps.examinations.models import (
    Examination,
    Question,
    AnswerOption,
    AttemptQuestion,
    ExaminationAttempt,
)
from apps.examinations.services import (
    create_examination_attempt,
    save_student_answer,
    submit_examination_attempt,
)
from apps.results.models import ExaminationResult
from apps.prizes.models import PrizeCategory, Prize, PrizeRedemption
from apps.prizes.services import (
    get_eligible_prizes,
    request_prize,
)


class PrizeExaminationIntegrationTests(TestCase):

    def setUp(self):
        self.student_user = User.objects.create_user(
            username="integration_student",
            email="integration_student@example.com",
            password="TestPass123!",
            role="STUDENT",
        )

        self.student = StudentProfile.objects.create(
            user=self.student_user,
            registration_number="BRL-INTEGRATION001",
            school_name="Integration Test School",
            class_level="Primary 5",
            competition_category="PRIMARY_SENIOR",
            is_approved=True,
        )

        self.competition = Competition.objects.create(
            name="Prize Integration Competition",
            slug="prize-integration-competition",
            status=Competition.Status.ACTIVE,
            is_published=True,
        )

        self.competition_category = CompetitionCategory.objects.create(
            competition=self.competition,
            level=CompetitionCategory.Level.PRIMARY_SENIOR,
            minimum_questions=5,
            examination_duration_minutes=60,
            pass_mark_percentage=Decimal("50.00"),
        )

        CompetitionRegistration.objects.create(
            student=self.student,
            competition=self.competition,
            category=self.competition_category,
            status=CompetitionRegistration.Status.APPROVED,
        )

        self.examination = Examination.objects.create(
            competition_category=self.competition_category,
            title="Prize Integration Examination",
            total_questions=5,
            duration_minutes=60,
            randomize_questions=False,
            randomize_options=False,
            is_published=True,
        )

        self.questions = []

        for index in range(5):
            question = Question.objects.create(
                category=self.competition_category,
                question_text=f"Integration question {index + 1}",
                difficulty=Question.Difficulty.EASY,
                marks=20,
                is_active=True,
            )

            correct_option = AnswerOption.objects.create(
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

            self.questions.append(
                (question, correct_option)
            )

        self.prize_category = PrizeCategory.objects.create(
            name="Integration Test Rewards",
            description="Rewards for examination integration tests",
            is_active=True,
        )

        self.bronze_prize = self.create_prize(
            "Integration Bronze Medal",
            "50.00",
            20,
        )

        self.silver_prize = self.create_prize(
            "Integration Silver Medal",
            "70.00",
            15,
        )

        self.gold_prize = self.create_prize(
            "Integration Gold Medal",
            "80.00",
            10,
        )

        self.attempt = None
        self.result = None

    def create_prize(self, name, minimum_percentage, quantity):
        return Prize.objects.create(
            category=self.prize_category,
            name=name,
            description=f"{name} integration test reward",
            quantity_available=quantity,
            availability=Prize.Availability.AVAILABLE,
            minimum_percentage=Decimal(minimum_percentage),
            is_published=True,
        )

    def complete_examination(self, correct_count=4):
        self.attempt = create_examination_attempt(
            examination_id=self.examination.pk,
            user=self.student_user,
        )

        attempt_questions = list(
            self.attempt.attempt_questions.select_related(
                "question"
            ).order_by("display_order")
        )

        self.assertEqual(len(attempt_questions), 5)

        for index, attempt_question in enumerate(attempt_questions):
            question, correct_option = self.questions[index]

            self.assertEqual(
                attempt_question.question_id,
                question.pk,
            )

            selected_option_id = (
                correct_option.pk
                if index < correct_count
                else question.options.get(
                    option_label="B"
                ).pk
            )

            save_student_answer(
                attempt_question_id=attempt_question.pk,
                selected_option_id=selected_option_id,
                user=self.student_user,
            )

        self.attempt = submit_examination_attempt(
            attempt_id=self.attempt.pk,
            performed_by=self.student_user,
        )

        self.result = ExaminationResult.objects.get(
            attempt=self.attempt
        )

        return self.result

    def test_examination_submission_generates_result_automatically(self):
        result = self.complete_examination(correct_count=4)

        self.assertEqual(
            self.attempt.status,
            ExaminationAttempt.Status.GRADED,
        )

        self.assertEqual(result.total_questions, 5)
        self.assertEqual(result.correct_answers, 4)
        self.assertEqual(result.incorrect_answers, 1)
        self.assertEqual(result.unanswered_questions, 0)
        self.assertEqual(result.percentage, Decimal("80.00"))

        self.assertEqual(
            result.qualification_status,
            ExaminationResult.QualificationStatus.PASSED,
        )

    def test_generated_result_unlocks_correct_prize_thresholds(self):
        result = self.complete_examination(correct_count=4)

        eligible_prizes = get_eligible_prizes(
            student_user=self.student_user,
            examination_result_id=result.pk,
        )

        eligible_ids = set(
            eligible_prizes.values_list("id", flat=True)
        )

        self.assertSetEqual(
            eligible_ids,
            {
                self.bronze_prize.pk,
                self.silver_prize.pk,
                self.gold_prize.pk,
            },
        )

    def test_student_can_request_gold_prize_after_80_percent_result(self):
        result = self.complete_examination(correct_count=4)

        redemption = request_prize(
            student_user=self.student_user,
            prize_id=self.gold_prize.pk,
            examination_result_id=result.pk,
        )

        self.assertEqual(
            redemption.status,
            PrizeRedemption.Status.PENDING,
        )

        self.gold_prize.refresh_from_db()

        self.assertEqual(
            self.gold_prize.quantity_available,
            9,
        )

    def test_failed_student_cannot_qualify_for_prizes(self):
        result = self.complete_examination(correct_count=2)

        self.assertEqual(result.percentage, Decimal("40.00"))

        self.assertEqual(
            result.qualification_status,
            ExaminationResult.QualificationStatus.FAILED,
        )

        eligible_prizes = get_eligible_prizes(
            student_user=self.student_user,
            examination_result_id=result.pk,
        )

        self.assertEqual(eligible_prizes.count(), 0)

    def test_student_cannot_request_gold_below_threshold(self):
        result = self.complete_examination(correct_count=3)

        self.assertEqual(result.percentage, Decimal("60.00"))

        with self.assertRaises(Exception):
            request_prize(
                student_user=self.student_user,
                prize_id=self.gold_prize.pk,
                examination_result_id=result.pk,
            )

        self.gold_prize.refresh_from_db()

        self.assertEqual(
            self.gold_prize.quantity_available,
            10,
        )
