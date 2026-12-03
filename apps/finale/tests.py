
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from apps.competition.models import Competition, CompetitionCategory
from apps.examinations.models import Examination, ExaminationAttempt
from apps.students.models import StudentProfile
from apps.results.models import ExaminationResult

from apps.finale.models import (
    Certificate,
    Finalist,
    FinalRanking,
    JudgeAssignment,
    JudgingCriterion,
    JudgingScore,
    Winner,
)
from apps.finale.services import (
    FinaleServiceError,
    qualify_finalist,
    confirm_finalist,
    assign_judge,
    submit_judging_score,
    calculate_finalist_score,
    calculate_competition_rankings,
    declare_winner,
    issue_certificate,
)


User = get_user_model()


class FinaleTestBase(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="finale_admin",
            email="admin@example.com",
            password="TestPassword123!",
            role="ADMIN",
            is_staff=True,
        )

        self.judge = User.objects.create_user(
            username="finale_judge",
            email="judge@example.com",
            password="TestPassword123!",
            role="JUDGE",
            is_active=True,
        )

        self.other_judge = User.objects.create_user(
            username="finale_judge2",
            email="judge2@example.com",
            password="TestPassword123!",
            role="JUDGE",
            is_active=True,
        )

        self.competition = Competition.objects.create(
            name="BEARILLY Test Competition",
            slug="bearilly-test-competition",
        )

        self.category = CompetitionCategory.objects.create(
            competition=self.competition,
            level=CompetitionCategory.Level.PRIMARY_JUNIOR,
        )

        self.examination = Examination.objects.create(
            competition_category=self.category,
            title="Finale Qualification Examination",
        )

        self.student_counter = 0

    def create_student_and_result(
        self,
        qualification_status=ExaminationResult.QualificationStatus.PASSED,
        approved=True,
    ):
        self.student_counter += 1
        number = self.student_counter

        user = User.objects.create_user(
            username=f"finale_student{number}",
            email=f"student{number}@example.com",
            password="TestPassword123!",
            role="STUDENT",
        )

        student = StudentProfile.objects.create(
            user=user,
            registration_number=f"BRL-STU-{number:04d}",
            school_name="BEARILLY Test School",
            class_level="Primary 4",
            competition_category=StudentProfile.CompetitionCategory.PRIMARY_JUNIOR,
            is_approved=approved,
        )

        attempt = ExaminationAttempt.objects.create(
            examination=self.examination,
            student=student,
            deadline_at=timezone.now() + timedelta(hours=1),
        )

        result = ExaminationResult.objects.create(
            attempt=attempt,
            student=student,
            competition=self.competition,
            category=self.category,
            qualification_status=qualification_status,
            percentage=Decimal("80.00"),
        )

        return student, result

    def create_qualified_finalist(self, approved=True):
        student, result = self.create_student_and_result(
            approved=approved,
        )
        finalist = qualify_finalist(result.pk, self.admin)
        return student, result, finalist

    def create_confirmed_finalist(self):
        student, result, finalist = self.create_qualified_finalist()
        confirm_finalist(finalist.pk, self.admin)
        finalist.refresh_from_db()
        return student, result, finalist


class FinalistQualificationTests(FinaleTestBase):
    def test_admin_can_qualify_approved_student_who_passed(self):
        student, result = self.create_student_and_result()

        finalist = qualify_finalist(result.pk, self.admin)

        self.assertEqual(finalist.student, student)
        self.assertEqual(finalist.competition, self.competition)
        self.assertEqual(finalist.category, self.category)
        self.assertEqual(finalist.qualification_result, result)
        self.assertEqual(finalist.status, Finalist.Status.QUALIFIED)
        self.assertTrue(finalist.finalist_number.startswith("BRL-FIN-"))

    def test_non_administrator_cannot_qualify_finalist(self):
        _, result = self.create_student_and_result()

        with self.assertRaises(FinaleServiceError):
            qualify_finalist(result.pk, self.judge)

    def test_failed_result_cannot_qualify(self):
        _, result = self.create_student_and_result(
            qualification_status=ExaminationResult.QualificationStatus.FAILED,
        )

        with self.assertRaises(FinaleServiceError):
            qualify_finalist(result.pk, self.admin)

    def test_unapproved_student_cannot_qualify(self):
        _, result = self.create_student_and_result(approved=False)

        with self.assertRaises(FinaleServiceError):
            qualify_finalist(result.pk, self.admin)

    def test_student_cannot_be_qualified_twice_for_same_competition(self):
        _, result = self.create_student_and_result()

        qualify_finalist(result.pk, self.admin)

        with self.assertRaises(FinaleServiceError):
            qualify_finalist(result.pk, self.admin)

    def test_finalist_number_is_unique(self):
        _, _, first = self.create_qualified_finalist()
        _, _, second = self.create_qualified_finalist()

        self.assertNotEqual(first.finalist_number, second.finalist_number)


class FinalistConfirmationTests(FinaleTestBase):
    def test_admin_can_confirm_qualified_finalist(self):
        _, _, finalist = self.create_qualified_finalist()

        confirmed = confirm_finalist(finalist.pk, self.admin)

        self.assertEqual(confirmed.status, Finalist.Status.CONFIRMED)
        self.assertIsNotNone(confirmed.confirmed_at)

    def test_non_administrator_cannot_confirm_finalist(self):
        _, _, finalist = self.create_qualified_finalist()

        with self.assertRaises(FinaleServiceError):
            confirm_finalist(finalist.pk, self.judge)

    def test_withdrawn_finalist_cannot_be_confirmed(self):
        _, _, finalist = self.create_qualified_finalist()
        finalist.status = Finalist.Status.WITHDRAWN
        finalist.save(update_fields=["status"])

        with self.assertRaises(FinaleServiceError):
            confirm_finalist(finalist.pk, self.admin)


class JudgeAssignmentTests(FinaleTestBase):
    def test_admin_can_assign_judge_to_confirmed_finalist(self):
        _, _, finalist = self.create_confirmed_finalist()

        assignment = assign_judge(
            finalist.pk,
            self.judge.pk,
            self.admin,
        )

        self.assertEqual(assignment.finalist, finalist)
        self.assertEqual(assignment.judge, self.judge)
        self.assertTrue(assignment.is_active)

    def test_unconfirmed_finalist_cannot_receive_judge(self):
        _, _, finalist = self.create_qualified_finalist()

        with self.assertRaises(FinaleServiceError):
            assign_judge(finalist.pk, self.judge.pk, self.admin)

    def test_non_administrator_cannot_assign_judge(self):
        _, _, finalist = self.create_confirmed_finalist()

        with self.assertRaises(FinaleServiceError):
            assign_judge(finalist.pk, self.judge.pk, self.judge)

    def test_non_judge_user_cannot_be_assigned(self):
        _, _, finalist = self.create_confirmed_finalist()
        student_user = finalist.student.user

        with self.assertRaises(FinaleServiceError):
            assign_judge(finalist.pk, student_user.pk, self.admin)

    def test_inactive_judge_cannot_be_assigned(self):
        _, _, finalist = self.create_confirmed_finalist()
        self.judge.is_active = False
        self.judge.save(update_fields=["is_active"])

        with self.assertRaises(FinaleServiceError):
            assign_judge(finalist.pk, self.judge.pk, self.admin)

    def test_duplicate_active_assignment_is_rejected(self):
        _, _, finalist = self.create_confirmed_finalist()

        assign_judge(finalist.pk, self.judge.pk, self.admin)

        with self.assertRaises(FinaleServiceError):
            assign_judge(finalist.pk, self.judge.pk, self.admin)

    def test_inactive_assignment_can_be_reactivated(self):
        _, _, finalist = self.create_confirmed_finalist()

        assignment = assign_judge(
            finalist.pk,
            self.judge.pk,
            self.admin,
        )
        assignment.is_active = False
        assignment.save(update_fields=["is_active"])

        reactivated = assign_judge(
            finalist.pk,
            self.judge.pk,
            self.admin,
        )

        self.assertEqual(reactivated.pk, assignment.pk)
        self.assertTrue(reactivated.is_active)


class JudgingScoreTests(FinaleTestBase):
    def setUp(self):
        super().setUp()
        _, _, self.finalist = self.create_confirmed_finalist()

        self.assignment = assign_judge(
            self.finalist.pk,
            self.judge.pk,
            self.admin,
        )

        self.criterion = JudgingCriterion.objects.create(
            competition=self.competition,
            name="Presentation",
            maximum_score=Decimal("100.00"),
            weight_percentage=Decimal("100.00"),
        )

    def test_judge_can_submit_valid_score(self):
        score = submit_judging_score(
            self.assignment.pk,
            self.criterion.pk,
            "85.00",
            self.judge,
            "Good presentation",
        )

        self.assertEqual(score.score, Decimal("85.00"))
        self.assertEqual(score.assignment, self.assignment)
        self.assertEqual(score.criterion, self.criterion)

    def test_judge_can_update_existing_score(self):
        first = submit_judging_score(
            self.assignment.pk,
            self.criterion.pk,
            "70.00",
            self.judge,
        )

        updated = submit_judging_score(
            self.assignment.pk,
            self.criterion.pk,
            "90.00",
            self.judge,
        )

        self.assertEqual(first.pk, updated.pk)
        self.assertEqual(updated.score, Decimal("90.00"))
        self.assertEqual(JudgingScore.objects.count(), 1)

    def test_another_judge_cannot_submit_score_for_assignment(self):
        with self.assertRaises(FinaleServiceError):
            submit_judging_score(
                self.assignment.pk,
                self.criterion.pk,
                "80.00",
                self.other_judge,
            )

    def test_score_above_maximum_is_rejected(self):
        with self.assertRaises(FinaleServiceError):
            submit_judging_score(
                self.assignment.pk,
                self.criterion.pk,
                "101.00",
                self.judge,
            )

    def test_negative_score_is_rejected(self):
        with self.assertRaises(FinaleServiceError):
            submit_judging_score(
                self.assignment.pk,
                self.criterion.pk,
                "-1.00",
                self.judge,
            )

    def test_invalid_score_is_rejected(self):
        with self.assertRaises(FinaleServiceError):
            submit_judging_score(
                self.assignment.pk,
                self.criterion.pk,
                "not-a-number",
                self.judge,
            )

    def test_inactive_assignment_cannot_submit_score(self):
        self.assignment.is_active = False
        self.assignment.save(update_fields=["is_active"])

        with self.assertRaises(FinaleServiceError):
            submit_judging_score(
                self.assignment.pk,
                self.criterion.pk,
                "80.00",
                self.judge,
            )

    def test_inactive_criterion_cannot_receive_score(self):
        self.criterion.is_active = False
        self.criterion.save(update_fields=["is_active"])

        with self.assertRaises(FinaleServiceError):
            submit_judging_score(
                self.assignment.pk,
                self.criterion.pk,
                "80.00",
                self.judge,
            )

    def test_criterion_from_another_competition_is_rejected(self):
        another_competition = Competition.objects.create(
            name="Another Competition",
            slug="another-competition",
        )
        another_criterion = JudgingCriterion.objects.create(
            competition=another_competition,
            name="Other Criterion",
        )

        with self.assertRaises(FinaleServiceError):
            submit_judging_score(
                self.assignment.pk,
                another_criterion.pk,
                "80.00",
                self.judge,
            )


class FinalScoreCalculationTests(FinaleTestBase):
    def test_weighted_score_uses_normalized_criterion_scores(self):
        _, _, finalist = self.create_confirmed_finalist()

        second_judge_assignment = assign_judge(
            finalist.pk,
            self.other_judge.pk,
            self.admin,
        )
        first_judge_assignment = assign_judge(
            finalist.pk,
            self.judge.pk,
            self.admin,
        )

        presentation = JudgingCriterion.objects.create(
            competition=self.competition,
            name="Presentation",
            maximum_score=Decimal("100.00"),
            weight_percentage=Decimal("60.00"),
        )
        creativity = JudgingCriterion.objects.create(
            competition=self.competition,
            name="Creativity",
            maximum_score=Decimal("50.00"),
            weight_percentage=Decimal("40.00"),
        )

        submit_judging_score(
            first_judge_assignment.pk,
            presentation.pk,
            "80",
            self.judge,
        )
        submit_judging_score(
            second_judge_assignment.pk,
            presentation.pk,
            "80",
            self.other_judge,
        )
        submit_judging_score(
            first_judge_assignment.pk,
            creativity.pk,
            "25",
            self.judge,
        )
        submit_judging_score(
            second_judge_assignment.pk,
            creativity.pk,
            "25",
            self.other_judge,
        )

        total = calculate_finalist_score(finalist.pk, self.admin)

        self.assertEqual(total, Decimal("68.00"))

    def test_calculation_requires_administrator(self):
        _, _, finalist = self.create_confirmed_finalist()

        with self.assertRaises(FinaleServiceError):
            calculate_finalist_score(finalist.pk, self.judge)

    def test_calculation_requires_active_criteria(self):
        _, _, finalist = self.create_confirmed_finalist()

        with self.assertRaises(FinaleServiceError):
            calculate_finalist_score(finalist.pk, self.admin)

    def test_calculation_requires_weights_to_total_100(self):
        _, _, finalist = self.create_confirmed_finalist()

        JudgingCriterion.objects.create(
            competition=self.competition,
            name="Presentation",
            weight_percentage=Decimal("50.00"),
        )

        with self.assertRaises(FinaleServiceError):
            calculate_finalist_score(finalist.pk, self.admin)

    def test_calculation_requires_judge_assignments(self):
        _, _, finalist = self.create_confirmed_finalist()

        JudgingCriterion.objects.create(
            competition=self.competition,
            name="Presentation",
            weight_percentage=Decimal("100.00"),
        )

        with self.assertRaises(FinaleServiceError):
            calculate_finalist_score(finalist.pk, self.admin)

    def test_calculation_requires_all_scores(self):
        _, _, finalist = self.create_confirmed_finalist()

        assignment = assign_judge(
            finalist.pk,
            self.judge.pk,
            self.admin,
        )

        JudgingCriterion.objects.create(
            competition=self.competition,
            name="Presentation",
            weight_percentage=Decimal("100.00"),
        )

        with self.assertRaises(FinaleServiceError):
            calculate_finalist_score(finalist.pk, self.admin)


class CompetitionRankingTests(FinaleTestBase):
    def prepare_scored_finalist(self, score):
        _, _, finalist = self.create_confirmed_finalist()

        assignment = assign_judge(
            finalist.pk,
            self.judge.pk,
            self.admin,
        )

        criterion, _ = JudgingCriterion.objects.get_or_create(
            competition=self.competition,
            name="Overall Performance",
            defaults={
                "maximum_score": Decimal("100.00"),
                "weight_percentage": Decimal("100.00"),
            },
        )

        submit_judging_score(
            assignment.pk,
            criterion.pk,
            str(score),
            self.judge,
        )

        return finalist

    def test_rankings_are_calculated_in_descending_order(self):
        first = self.prepare_scored_finalist(90)
        second = self.prepare_scored_finalist(70)

        rankings = calculate_competition_rankings(
            self.competition.pk,
            self.admin,
        )

        self.assertEqual(len(rankings), 2)

        first_ranking = FinalRanking.objects.get(finalist=first)
        second_ranking = FinalRanking.objects.get(finalist=second)

        self.assertEqual(first_ranking.rank, 1)
        self.assertEqual(second_ranking.rank, 2)

    def test_equal_scores_receive_competition_ranks(self):
        first = self.prepare_scored_finalist(90)
        second = self.prepare_scored_finalist(90)
        third = self.prepare_scored_finalist(70)

        calculate_competition_rankings(
            self.competition.pk,
            self.admin,
        )

        self.assertEqual(
            FinalRanking.objects.get(finalist=first).rank,
            1,
        )
        self.assertEqual(
            FinalRanking.objects.get(finalist=second).rank,
            1,
        )
        self.assertEqual(
            FinalRanking.objects.get(finalist=third).rank,
            3,
        )

    def test_ranking_calculation_requires_administrator(self):
        with self.assertRaises(FinaleServiceError):
            calculate_competition_rankings(
                self.competition.pk,
                self.judge,
            )

    def test_ranking_calculation_requires_confirmed_finalists(self):
        self.create_qualified_finalist()

        with self.assertRaises(FinaleServiceError):
            calculate_competition_rankings(
                self.competition.pk,
                self.admin,
            )


class WinnerAndCertificateTests(FinaleTestBase):
    def create_ranked_finalist(self):
        _, _, finalist = self.create_confirmed_finalist()

        assignment = assign_judge(
            finalist.pk,
            self.judge.pk,
            self.admin,
        )

        criterion = JudgingCriterion.objects.create(
            competition=self.competition,
            name="Overall Performance",
            maximum_score=Decimal("100.00"),
            weight_percentage=Decimal("100.00"),
        )

        submit_judging_score(
            assignment.pk,
            criterion.pk,
            "95.00",
            self.judge,
        )

        calculate_competition_rankings(
            self.competition.pk,
            self.admin,
        )

        return finalist

    def test_admin_can_declare_ranked_finalist_as_winner(self):
        finalist = self.create_ranked_finalist()

        winner = declare_winner(
            finalist.pk,
            Winner.AwardType.FIRST,
            "First Place",
            self.admin,
        )

        self.assertEqual(winner.finalist, finalist)
        self.assertEqual(winner.competition, self.competition)
        self.assertEqual(winner.award_type, Winner.AwardType.FIRST)

    def test_winner_cannot_be_declared_without_ranking(self):
        _, _, finalist = self.create_confirmed_finalist()

        with self.assertRaises(FinaleServiceError):
            declare_winner(
                finalist.pk,
                Winner.AwardType.FIRST,
                "First Place",
                self.admin,
            )

    def test_non_administrator_cannot_declare_winner(self):
        finalist = self.create_ranked_finalist()

        with self.assertRaises(FinaleServiceError):
            declare_winner(
                finalist.pk,
                Winner.AwardType.FIRST,
                "First Place",
                self.judge,
            )

    def test_finalist_cannot_receive_multiple_winner_awards(self):
        finalist = self.create_ranked_finalist()

        declare_winner(
            finalist.pk,
            Winner.AwardType.FIRST,
            "First Place",
            self.admin,
        )

        with self.assertRaises(FinaleServiceError):
            declare_winner(
                finalist.pk,
                Winner.AwardType.SECOND,
                "Second Place",
                self.admin,
            )

    def test_certificate_can_be_issued_for_winner(self):
        finalist = self.create_ranked_finalist()
        winner = declare_winner(
            finalist.pk,
            Winner.AwardType.FIRST,
            "First Place",
            self.admin,
        )

        certificate = issue_certificate(winner.pk, self.admin)

        self.assertEqual(certificate.winner, winner)
        self.assertTrue(certificate.is_valid)
        self.assertIsNotNone(certificate.issued_at)
        self.assertTrue(
            certificate.certificate_number.startswith("BRL-CERT-")
        )

    def test_certificate_issuance_is_idempotent(self):
        finalist = self.create_ranked_finalist()
        winner = declare_winner(
            finalist.pk,
            Winner.AwardType.FIRST,
            "First Place",
            self.admin,
        )

        first = issue_certificate(winner.pk, self.admin)
        second = issue_certificate(winner.pk, self.admin)

        self.assertEqual(first.pk, second.pk)
        self.assertEqual(Certificate.objects.count(), 1)

    def test_revoked_certificate_cannot_be_reissued(self):
        finalist = self.create_ranked_finalist()
        winner = declare_winner(
            finalist.pk,
            Winner.AwardType.FIRST,
            "First Place",
            self.admin,
        )

        certificate = issue_certificate(winner.pk, self.admin)
        certificate.is_valid = False
        certificate.save(update_fields=["is_valid"])

        with self.assertRaises(FinaleServiceError):
            issue_certificate(winner.pk, self.admin)

    def test_non_administrator_cannot_issue_certificate(self):
        finalist = self.create_ranked_finalist()
        winner = declare_winner(
            finalist.pk,
            Winner.AwardType.FIRST,
            "First Place",
            self.admin,
        )

        with self.assertRaises(FinaleServiceError):
            issue_certificate(winner.pk, self.judge)
