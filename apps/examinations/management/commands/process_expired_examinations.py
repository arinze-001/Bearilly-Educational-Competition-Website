from django.core.management.base import BaseCommand

from apps.examinations.services import auto_submit_expired_attempts


class Command(BaseCommand):
    help = "Automatically submit all expired examination attempts."

    def handle(self, *args, **options):
        processed = auto_submit_expired_attempts()

        self.stdout.write(
            self.style.SUCCESS(
                f"Expired examination attempts processed: {processed}"
            )
        )