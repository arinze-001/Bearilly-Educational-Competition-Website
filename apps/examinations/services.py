
import random

from decimal import Decimal
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from apps.examinations.models import (
    Examination,
    ExaminationAttempt,
    AttemptQuestion,
    StudentAnswer,
)

from apps.students.models import StudentProfile
from apps.competition.models import CompetitionRegistration
from apps.results.services import generate_examination_result


def format_competition_datetime(value):
    return timezone.localtime(value).strftime("%d %B %Y at %I:%M %p")


@transaction.atomic
def create_examination_attempt(examination_id, user):
    examination = (
        Examination.objects
        .select_for_update()
        .select_related(
            "subject",
            "competition_category",
            "competition_category__competition",
        )
        .filter(
            id=examination_id,
            is_published=True,
        )
        .first()
    )

    if examination is None:
        raise ValueError("Examination not found or not published.")

    student = StudentProfile.objects.filter(
        user=user,
        is_approved=True,
    ).first()

    if student is None:
        raise ValueError("An approved student profile is required.")

    category = examination.competition_category
    competition = category.competition
    current_time = timezone.now()

    # Check competition dates before looking up an existing attempt.
    if competition.start_date and current_time < competition.start_date:
        opening_time = format_competition_datetime(
            competition.start_date
        )
        raise ValueError(
            f"This examination has not opened yet. "
            f"It will open on {opening_time}."
        )

    if competition.end_date and current_time >= competition.end_date:
        closing_time = format_competition_datetime(
            competition.end_date
        )
        raise ValueError(
            f"This competition has closed. "
            f"It closed on {closing_time}."
        )

    existing_attempt = ExaminationAttempt.objects.select_for_update().filter(
        examination=examination,
        student=student,
    ).first()

    if existing_attempt:
        if (
            existing_attempt.status == ExaminationAttempt.Status.IN_PROGRESS
            and timezone.now() >= existing_attempt.deadline_at
        ):
            return submit_examination_attempt(
                existing_attempt.id,
                auto=True,
            )

        return existing_attempt

    registration = CompetitionRegistration.objects.filter(
        student=student,
        competition=competition,
        category=category,
        status=CompetitionRegistration.Status.APPROVED,
    ).exists()

    if not registration:
        raise ValueError(
            "An approved competition registration is required."
        )

    # SUBJECT-AWARE QUESTION SELECTION
    #
    # Each examination must select questions from its own subject
    # and school division.
    #
    # Subjectless examinations are supported temporarily for existing
    # legacy test records while the Mathematics data migration is prepared.

    if examination.subject_id:
        subject = examination.subject

        if not subject.is_active:
            raise ValueError(
                "This examination subject is currently inactive."
            )

        if subject.competition_id != competition.id:
            raise ValueError(
                "The examination subject does not belong "
                "to this competition."
            )

        if not subject.available_categories.filter(
            pk=category.pk
        ).exists():
            raise ValueError(
                "This subject is not available for this school division."
            )

        question_queryset = category.questions.filter(
            is_active=True,
            subject_id=examination.subject_id,
        )

    else:
        # Temporary backward compatibility for existing test examinations.
        # These examinations can only use questions without a subject.
        question_queryset = category.questions.filter(
            is_active=True,
            subject__isnull=True,
        )

    questions = list(
        question_queryset.prefetch_related("options")
    )

    if len(questions) < examination.total_questions:
        raise ValueError(
            "There are not enough active questions for this examination."
        )

    if examination.randomize_questions:
        random.shuffle(questions)
    else:
        questions.sort(key=lambda question: question.id)

    selected_questions = questions[:examination.total_questions]

    for question in selected_questions:
        if len(question.options.all()) < 2:
            raise ValueError(
                f"Question {question.id} must have at least two answer options."
            )

    deadline = timezone.now() + timedelta(
        minutes=examination.duration_minutes
    )

    attempt = ExaminationAttempt.objects.create(
        examination=examination,
        student=student,
        attempt_number=1,
        deadline_at=deadline,
    )

    attempt_questions = []

    for index, question in enumerate(selected_questions, start=1):
        options = list(question.options.all())

        if examination.randomize_options:
            random.shuffle(options)

        attempt_questions.append(
            AttemptQuestion(
                attempt=attempt,
                question=question,
                display_order=index,
                option_order=[option.id for option in options],
            )
        )

    AttemptQuestion.objects.bulk_create(attempt_questions)

    return attempt


def save_student_answer(attempt_question_id, selected_option_id, user):
    expired_attempt_id = None
    answer = None

    with transaction.atomic():
        question_reference = AttemptQuestion.objects.filter(
            id=attempt_question_id,
            attempt__student__user=user,
        ).values(
            "attempt_id"
        ).first()

        if question_reference is None:
            raise ValueError("Examination question not found.")

        attempt = ExaminationAttempt.objects.select_for_update().filter(
            id=question_reference["attempt_id"],
            student__user=user,
        ).first()

        if attempt is None:
            raise ValueError("Examination attempt not found.")

        attempt_question = AttemptQuestion.objects.select_for_update().filter(
            id=attempt_question_id,
            attempt=attempt,
        ).select_related(
            "question"
        ).first()

        if attempt_question is None:
            raise ValueError("Examination question not found.")

        if attempt.status != ExaminationAttempt.Status.IN_PROGRESS:
            raise ValueError("This examination is no longer active.")

        if timezone.now() >= attempt.deadline_at:
            expired_attempt_id = attempt.id
        else:
            selected_option = None

            if selected_option_id is not None:
                selected_option = attempt_question.question.options.filter(
                    id=selected_option_id
                ).first()

                if selected_option is None:
                    raise ValueError(
                        "The selected option does not belong to this question."
                    )

            answer, _ = StudentAnswer.objects.update_or_create(
                attempt_question=attempt_question,
                defaults={
                    "selected_option": selected_option,
                },
            )

    if expired_attempt_id is not None:
        submit_examination_attempt(
            expired_attempt_id,
            auto=True,
        )
        raise ValueError("Examination time has expired.")

    return answer


@transaction.atomic
def submit_examination_attempt(attempt_id, auto=False, performed_by=None):
    attempt = ExaminationAttempt.objects.select_for_update().filter(
        id=attempt_id
    ).first()

    if attempt is None:
        raise ValueError("Examination attempt not found.")

    if attempt.status != ExaminationAttempt.Status.IN_PROGRESS:
        return attempt

    if timezone.now() >= attempt.deadline_at:
        auto = True

    attempt_questions = list(
        AttemptQuestion.objects.filter(
            attempt=attempt
        ).select_related("question")
    )

    answers = {
        answer.attempt_question_id: answer
        for answer in StudentAnswer.objects.filter(
            attempt_question__attempt=attempt
        ).select_related("selected_option")
    }

    total_marks = Decimal("0.00")
    marks_obtained = Decimal("0.00")

    for attempt_question in attempt_questions:
        question = attempt_question.question
        question_marks = Decimal(str(question.marks))

        total_marks += question_marks

        answer = answers.get(attempt_question.id)

        if answer and answer.selected_option:
            if (
                answer.selected_option.question_id == question.id
                and answer.selected_option.is_correct
            ):
                marks_obtained += question_marks

    if total_marks > 0:
        percentage = (
            marks_obtained / total_marks
        ) * Decimal("100")
    else:
        percentage = Decimal("0.00")

    percentage = percentage.quantize(Decimal("0.01"))

    pass_mark = Decimal(
        str(
            attempt.examination.competition_category.pass_mark_percentage
        )
    )

    submitted_at = timezone.now()

    release_time = submitted_at + timedelta(
        hours=attempt.examination.answer_release_delay_hours
    )

    attempt.total_marks = total_marks
    attempt.marks_obtained = marks_obtained
    attempt.percentage = percentage
    attempt.is_passed = percentage >= pass_mark
    attempt.submitted_at = submitted_at
    attempt.answers_released_at = release_time

    if auto:
        attempt.status = ExaminationAttempt.Status.AUTO_SUBMITTED
    else:
        attempt.status = ExaminationAttempt.Status.GRADED

    attempt.save(
        update_fields=[
            "total_marks",
            "marks_obtained",
            "percentage",
            "is_passed",
            "submitted_at",
            "answers_released_at",
            "status",
        ]
    )

    generate_examination_result(
        attempt=attempt,
        performed_by=performed_by,
    )

    return attempt


def auto_submit_expired_attempts():
    expired_attempt_ids = list(
        ExaminationAttempt.objects.filter(
            status=ExaminationAttempt.Status.IN_PROGRESS,
            deadline_at__lte=timezone.now(),
        ).values_list("id", flat=True)
    )

    processed = 0

    for attempt_id in expired_attempt_ids:
        attempt = submit_examination_attempt(
            attempt_id,
            auto=True,
        )

        if attempt.status == ExaminationAttempt.Status.AUTO_SUBMITTED:
            processed += 1

    return processed
