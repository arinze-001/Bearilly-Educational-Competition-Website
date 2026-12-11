
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from apps.results.models import (
    ExaminationResult,
    ResultAuditLog,
)

from apps.examinations.models import (
    ExaminationAttempt,
    StudentAnswer,
)

from apps.certificates.services import (
    create_completion_certificate_application,
)


def result_snapshot(result):
    return {
        "total_questions": result.total_questions,
        "correct_answers": result.correct_answers,
        "incorrect_answers": result.incorrect_answers,
        "unanswered_questions": result.unanswered_questions,
        "total_marks": str(result.total_marks),
        "marks_obtained": str(result.marks_obtained),
        "percentage": str(result.percentage),
        "qualification_status": result.qualification_status,
    }


@transaction.atomic
def generate_examination_result(attempt, performed_by=None):
    if isinstance(attempt, int):
        attempt = ExaminationAttempt.objects.select_for_update().get(
            id=attempt
        )
    else:
        attempt = ExaminationAttempt.objects.select_for_update().get(
            id=attempt.id
        )

    if attempt.status == ExaminationAttempt.Status.IN_PROGRESS:
        raise ValueError(
            "An examination must be submitted before generating its result."
        )

    attempt_questions = list(
        attempt.attempt_questions.select_related(
            "question"
        ).all()
    )

    answers = {
        answer.attempt_question_id: answer
        for answer in StudentAnswer.objects.filter(
            attempt_question__attempt=attempt
        ).select_related("selected_option")
    }

    total_questions = len(attempt_questions)
    correct_answers = 0
    incorrect_answers = 0
    unanswered_questions = 0

    total_marks = Decimal("0.00")
    marks_obtained = Decimal("0.00")

    for attempt_question in attempt_questions:
        question = attempt_question.question
        question_marks = Decimal(str(question.marks))

        total_marks += question_marks

        answer = answers.get(attempt_question.id)

        if answer is None or answer.selected_option_id is None:
            unanswered_questions += 1
            continue

        if (
            answer.selected_option.question_id == question.id
            and answer.selected_option.is_correct
        ):
            correct_answers += 1
            marks_obtained += question_marks
        else:
            incorrect_answers += 1

    if total_marks > 0:
        percentage = (
            marks_obtained / total_marks
        ) * Decimal("100")
    else:
        percentage = Decimal("0.00")

    percentage = percentage.quantize(Decimal("0.01"))

    category = attempt.examination.competition_category

    if percentage >= Decimal(str(category.pass_mark_percentage)):
        qualification_status = (
            ExaminationResult.QualificationStatus.PASSED
        )
    else:
        qualification_status = (
            ExaminationResult.QualificationStatus.FAILED
        )

    result, created = (
        ExaminationResult.objects.select_for_update().get_or_create(
            attempt=attempt,
            defaults={
                "student": attempt.student,
                "competition": category.competition,
                "category": category,
                "total_questions": total_questions,
                "correct_answers": correct_answers,
                "incorrect_answers": incorrect_answers,
                "unanswered_questions": unanswered_questions,
                "total_marks": total_marks,
                "marks_obtained": marks_obtained,
                "percentage": percentage,
                "qualification_status": qualification_status,
                "graded_at": timezone.now(),
            },
        )
    )

    if created:
        ResultAuditLog.objects.create(
            result=result,
            action="RESULT_CREATED",
            previous_value={},
            new_value=result_snapshot(result),
            performed_by=performed_by,
            notes="Examination result generated automatically.",
        )

        create_completion_certificate_application(result)
        return result

    previous_value = result_snapshot(result)

    result.student = attempt.student
    result.competition = category.competition
    result.category = category
    result.total_questions = total_questions
    result.correct_answers = correct_answers
    result.incorrect_answers = incorrect_answers
    result.unanswered_questions = unanswered_questions
    result.total_marks = total_marks
    result.marks_obtained = marks_obtained
    result.percentage = percentage
    result.qualification_status = qualification_status
    result.graded_at = timezone.now()

    result.save()

    new_value = result_snapshot(result)

    if previous_value != new_value:
        ResultAuditLog.objects.create(
            result=result,
            action="RESULT_UPDATED",
            previous_value=previous_value,
            new_value=new_value,
            performed_by=performed_by,
            notes="Examination result recalculated.",
        )

    create_completion_certificate_application(result)
    return result
