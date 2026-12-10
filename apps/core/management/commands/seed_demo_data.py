import secrets
import string

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.core.models import (
    AcademicCategory,
    Exam,
    Prize,
    Question,
)
from apps.students.models import StudentProfile


User = get_user_model()


def demo_password():
    alphabet = string.ascii_letters + string.digits + "!@#$%"
    return "".join(secrets.choice(alphabet) for _ in range(18))


class Command(BaseCommand):
    help = "Create local demo accounts, one five-question exam, and two prizes."

    def add_arguments(self, parser):
        parser.add_argument(
            "--allow-non-debug",
            action="store_true",
            help="Allow demo data seeding when DEBUG is disabled.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG and not options["allow_non_debug"]:
            raise CommandError(
                "Refusing to seed demo accounts with DEBUG disabled. "
                "Use --allow-non-debug only for an intentional test database."
            )

        seeded_users: list[tuple[str, User, bool, str | None]] = [
            (
                "Admin",
                *self.get_user(
                    username="demo-admin",
                    email="demo-admin@example.test",
                    role=User.Role.ADMIN,
                    is_staff=True,
                    is_superuser=True,
                    is_email_verified=True,
                ),
            ),
            (
                "Primary 3 student",
                *self.get_user(
                    username="demo-primary3",
                    email="demo-primary3@example.test",
                    role=User.Role.STUDENT,
                    is_email_verified=True,
                ),
            ),
            (
                "SS3 student",
                *self.get_user(
                    username="demo-ss3",
                    email="demo-ss3@example.test",
                    role=User.Role.STUDENT,
                    is_email_verified=True,
                ),
            ),
        ]
        profiles = (
            (
                seeded_users[1][1],
                "BEC-DEMO-PRIMARY3",
                "Bearilly Demo Primary School",
                "Primary 3",
                StudentProfile.CompetitionCategory.PRIMARY_JUNIOR,
            ),
            (
                seeded_users[2][1],
                "BEC-DEMO-SS3",
                "Bearilly Demo Secondary School",
                "SS3",
                StudentProfile.CompetitionCategory.SENIOR_SECONDARY,
            ),
        )
        for (
            user,
            registration_number,
            school_name,
            class_level,
            category,
        ) in profiles:
            StudentProfile.objects.update_or_create(
                user=user,
                defaults={
                    "registration_number": registration_number,
                    "school_name": school_name,
                    "class_level": class_level,
                    "competition_category": category,
                    "is_approved": True,
                },
            )

        credentials = [
            (label, user.username, password)
            for label, user, created, password in seeded_users
            if created
        ]

        exam, _ = Exam.objects.get_or_create(
            subject="General Knowledge",
            academic_category=AcademicCategory.PRIMARY,
            defaults={"duration_minutes": 20},
        )
        questions = (
            (
                "Which planet is known as the Red Planet?",
                "Earth",
                "Mars",
                "Venus",
                "Jupiter",
                Question.CorrectOption.B,
            ),
            (
                "How many sides does a triangle have?",
                "Two",
                "Three",
                "Four",
                "Five",
                Question.CorrectOption.B,
            ),
            (
                "Which gas do plants absorb from the air?",
                "Oxygen",
                "Nitrogen",
                "Carbon dioxide",
                "Hydrogen",
                Question.CorrectOption.C,
            ),
            (
                "What is 9 multiplied by 6?",
                "45",
                "54",
                "56",
                "63",
                Question.CorrectOption.B,
            ),
            (
                "Which is the largest ocean on Earth?",
                "Atlantic Ocean",
                "Indian Ocean",
                "Arctic Ocean",
                "Pacific Ocean",
                Question.CorrectOption.D,
            ),
        )
        for question_text, option_a, option_b, option_c, option_d, answer in questions:
            Question.objects.get_or_create(
                exam=exam,
                question_text=question_text,
                defaults={
                    "option_a": option_a,
                    "option_b": option_b,
                    "option_c": option_c,
                    "option_d": option_d,
                    "correct_option": answer,
                },
            )

        prizes = (
            ("Stage 1 Certificate", "A certificate for completing Stage 1.", 1),
            ("Stage 2 Learning Kit", "A learning kit unlocked at Stage 2.", 2),
        )
        for title, description, stage in prizes:
            Prize.objects.get_or_create(
                title=title,
                defaults={
                    "description": description,
                    "unlocked_at_stage": stage,
                },
            )

        self.stdout.write(self.style.SUCCESS("Demo data is ready."))
        for label, username, password in credentials:
            self.stdout.write(f"{label}: username={username} password={password}")
        if len(credentials) < 3:
            self.stdout.write(
                "Existing demo accounts were left unchanged; their passwords "
                "are not displayed."
            )

    @staticmethod
    def get_user(
        username: str,
        email: str,
        role: str,
        **extra_fields,
    ) -> tuple[User, bool, str | None]:
        user = User.objects.filter(username=username).first()
        if user:
            changed_fields = []
            for field, value in {
                "email": email,
                "role": role,
                "is_active": True,
                **extra_fields,
            }.items():
                if getattr(user, field) != value:
                    setattr(user, field, value)
                    changed_fields.append(field)
            if changed_fields:
                user.save(update_fields=changed_fields)
            return user, False, None

        password = demo_password()
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            **extra_fields,
            role=role,
        )
        return user, True, password
