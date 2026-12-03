
import uuid
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.results.models import ExaminationResult

from apps.finale.models import (
    Finalist,
    JudgingCriterion,
    JudgeAssignment,
    JudgingScore,
    FinalRanking,
    Winner,
    Certificate,
)


class FinaleServiceError(Exception):
    pass


def is_finale_administrator(user):
    return (
        user.is_authenticated
        and (
            user.is_staff
            or user.is_superuser
            or getattr(user, "role", None) in ["ADMIN", "STAFF"]
        )
    )


def require_finale_administrator(user):
    if not is_finale_administrator(user):
        raise FinaleServiceError(
            "You do not have permission to manage the Grand Finale."
        )


def get_object_or_404_finalist(finalist_id):
    try:
        return Finalist.objects.select_related(
            "competition",
            "student",
        ).get(pk=finalist_id)
    except Finalist.DoesNotExist:
        raise FinaleServiceError("Finalist not found.")


def generate_finalist_number():
    return "BRL-FIN-" + uuid.uuid4().hex[:12].upper()


def qualify_finalist(result_id, administrator):
    require_finale_administrator(administrator)

    with transaction.atomic():
        try:
            result = (
                ExaminationResult.objects
                .select_related(
                    "student",
                    "competition",
                    "category",
                )
                .get(pk=result_id)
            )
        except ExaminationResult.DoesNotExist:
            raise FinaleServiceError(
                "Examination result not found."
            )

        if result.qualification_status != "PASSED":
            raise FinaleServiceError(
                "Only students who passed the examination can qualify."
            )

        if not result.student.is_approved:
            raise FinaleServiceError(
                "The student profile must be approved."
            )

        finalist, created = Finalist.objects.get_or_create(
            student=result.student,
            competition=result.competition,
            defaults={
                "category": result.category,
                "qualification_result": result,
                "status": Finalist.Status.QUALIFIED,
                "finalist_number": generate_finalist_number(),
            },
        )

        if not created:
            raise FinaleServiceError(
                "This student is already registered as a finalist."
            )

        return finalist


def confirm_finalist(finalist_id, administrator):
    require_finale_administrator(administrator)

    with transaction.atomic():
        finalist = (
            Finalist.objects
            .select_for_update()
            .filter(pk=finalist_id)
            .first()
        )

        if finalist is None:
            raise FinaleServiceError("Finalist not found.")

        if finalist.status != Finalist.Status.QUALIFIED:
            raise FinaleServiceError(
                "Only qualified finalists can be confirmed."
            )

        finalist.status = Finalist.Status.CONFIRMED
        finalist.confirmed_at = timezone.now()

        finalist.save(
            update_fields=["status", "confirmed_at"]
        )

        return finalist


def assign_judge(finalist_id, judge_id, administrator):
    require_finale_administrator(administrator)

    with transaction.atomic():
        finalist = (
            Finalist.objects
            .select_for_update()
            .filter(pk=finalist_id)
            .first()
        )

        if finalist is None:
            raise FinaleServiceError("Finalist not found.")

        if finalist.status != Finalist.Status.CONFIRMED:
            raise FinaleServiceError(
                "Only confirmed finalists can be assigned judges."
            )

        try:
            judge = User.objects.get(
                pk=judge_id,
                role="JUDGE",
                is_active=True,
            )
        except User.DoesNotExist:
            raise FinaleServiceError(
                "An active judge account was not found."
            )

        assignment, created = JudgeAssignment.objects.get_or_create(
            finalist=finalist,
            judge=judge,
            defaults={"is_active": True},
        )

        if not created:
            if assignment.is_active:
                raise FinaleServiceError(
                    "This judge is already assigned to this finalist."
                )

            assignment.is_active = True
            assignment.assigned_at = timezone.now()

            assignment.save(
                update_fields=["is_active", "assigned_at"]
            )

        return assignment


def submit_judging_score(
    assignment_id,
    criterion_id,
    score,
    judge,
    comments="",
):
    try:
        score = Decimal(str(score))
    except (InvalidOperation, TypeError, ValueError):
        raise FinaleServiceError(
            "Enter a valid numerical score."
        )

    if not score.is_finite():
        raise FinaleServiceError(
            "Enter a valid finite numerical score."
        )

    with transaction.atomic():
        assignment = (
            JudgeAssignment.objects
            .select_for_update()
            .select_related("finalist")
            .filter(pk=assignment_id)
            .first()
        )

        if assignment is None:
            raise FinaleServiceError(
                "Judging assignment not found."
            )

        if assignment.judge_id != judge.id:
            raise FinaleServiceError(
                "You are not assigned to judge this finalist."
            )

        if not assignment.is_active:
            raise FinaleServiceError(
                "This judging assignment is inactive."
            )

        if assignment.finalist.status != Finalist.Status.CONFIRMED:
            raise FinaleServiceError(
                "This finalist is not currently eligible for judging."
            )

        try:
            criterion = JudgingCriterion.objects.get(
                pk=criterion_id,
                competition=assignment.finalist.competition,
                is_active=True,
            )
        except JudgingCriterion.DoesNotExist:
            raise FinaleServiceError(
                "An active judging criterion was not found."
            )

        if score < 0 or score > criterion.maximum_score:
            raise FinaleServiceError(
                f"Score must be between 0 and {criterion.maximum_score}."
            )

        judging_score, _ = JudgingScore.objects.update_or_create(
            assignment=assignment,
            criterion=criterion,
            defaults={
                "score": score,
                "comments": comments,
            },
        )

        return judging_score


def calculate_finalist_score(finalist_id, administrator):
    require_finale_administrator(administrator)

    finalist = get_object_or_404_finalist(finalist_id)

    criteria = JudgingCriterion.objects.filter(
        competition=finalist.competition,
        is_active=True,
    )

    if not criteria.exists():
        raise FinaleServiceError(
            "No active judging criteria are configured."
        )

    total_weight = sum(
        (criterion.weight_percentage for criterion in criteria),
        Decimal("0"),
    )

    if total_weight != Decimal("100"):
        raise FinaleServiceError(
            "Active judging criteria must have weights totaling 100%."
        )

    assignments = JudgeAssignment.objects.filter(
        finalist=finalist,
        is_active=True,
    )

    if not assignments.exists():
        raise FinaleServiceError(
            "No active judges are assigned to this finalist."
        )

    weighted_total = Decimal("0")
    assignment_count = assignments.count()

    for criterion in criteria:
        if criterion.maximum_score <= 0:
            raise FinaleServiceError(
                f"The maximum score for {criterion.name} must be greater than zero."
            )

        scores = JudgingScore.objects.filter(
            assignment__in=assignments,
            criterion=criterion,
        )

        score_entries = list(scores)

        if len(score_entries) != assignment_count:
            raise FinaleServiceError(
                f"Not all assigned judges have scored: {criterion.name}."
            )

        average_score = (
            sum(
                (entry.score for entry in score_entries),
                Decimal("0"),
            )
            / Decimal(assignment_count)
        )

        normalized_score = (
            average_score / criterion.maximum_score
        ) * Decimal("100")

        weighted_total += (
            normalized_score
            * criterion.weight_percentage
            / Decimal("100")
        )

    return weighted_total.quantize(Decimal("0.01"))


def calculate_competition_rankings(competition_id, administrator):
    require_finale_administrator(administrator)

    with transaction.atomic():
        finalists = list(
            Finalist.objects
            .select_for_update()
            .filter(
                competition_id=competition_id,
                status=Finalist.Status.CONFIRMED,
            )
        )

        if not finalists:
            raise FinaleServiceError(
                "No confirmed finalists are available."
            )

        scored_finalists = []

        for finalist in finalists:
            score = calculate_finalist_score(
                finalist.id,
                administrator,
            )

            scored_finalists.append((finalist, score))

        scored_finalists.sort(
            key=lambda item: item[1],
            reverse=True,
        )

        rankings = []
        previous_score = None
        current_rank = 0

        for index, (finalist, score) in enumerate(
            scored_finalists,
            start=1,
        ):
            if score != previous_score:
                current_rank = index

            ranking, _ = FinalRanking.objects.update_or_create(
                finalist=finalist,
                defaults={
                    "total_score": score,
                    "rank": current_rank,
                },
            )

            rankings.append(ranking)
            previous_score = score

        return rankings


def declare_winner(
    finalist_id,
    award_type,
    award_title,
    administrator,
):
    require_finale_administrator(administrator)

    valid_awards = [
        choice[0] for choice in Winner.AwardType.choices
    ]

    if award_type not in valid_awards:
        raise FinaleServiceError(
            "Invalid award type."
        )

    with transaction.atomic():
        finalist = (
            Finalist.objects
            .select_for_update()
            .filter(pk=finalist_id)
            .first()
        )

        if finalist is None:
            raise FinaleServiceError("Finalist not found.")

        if finalist.status != Finalist.Status.CONFIRMED:
            raise FinaleServiceError(
                "Only confirmed finalists can receive awards."
            )

        ranking = FinalRanking.objects.filter(
            finalist=finalist
        ).first()

        if ranking is None:
            raise FinaleServiceError(
                "Calculate competition rankings before declaring winners."
            )

        if Winner.objects.filter(
            finalist=finalist,
            competition=finalist.competition,
        ).exists():
            raise FinaleServiceError(
                "A winner award has already been created for this finalist."
            )

        return Winner.objects.create(
            finalist=finalist,
            competition=finalist.competition,
            award_type=award_type,
            award_title=award_title,
            announced_at=timezone.now(),
        )


def issue_certificate(
    winner_id,
    administrator,
    certificate_file=None,
):
    require_finale_administrator(administrator)

    with transaction.atomic():
        winner = (
            Winner.objects
            .select_for_update()
            .filter(pk=winner_id)
            .first()
        )

        if winner is None:
            raise FinaleServiceError("Winner not found.")

        certificate, created = Certificate.objects.get_or_create(
            winner=winner,
            defaults={
                "certificate_number": (
                    "BRL-CERT-" + uuid.uuid4().hex[:12].upper()
                ),
                "is_valid": True,
                "issued_at": timezone.now(),
            },
        )

        if not certificate.is_valid:
            raise FinaleServiceError(
                "This certificate has been revoked."
            )

        update_fields = []

        if certificate.issued_at is None:
            certificate.issued_at = timezone.now()
            update_fields.append("issued_at")

        if certificate_file is not None:
            certificate.file = certificate_file
            update_fields.append("file")

        if update_fields:
            certificate.save(update_fields=update_fields)

        return certificate
