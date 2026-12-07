from django.core.management.base import BaseCommand

from apps.integrations.models import IntegrationProvider


PROVIDERS = [
    {
        "name": "OpenAI",
        "slug": "openai",
        "category": "AI",
        "description": "OpenAI AI models and API services.",
    },
    {
        "name": "Google Gemini",
        "slug": "google-gemini",
        "category": "AI",
        "description": "Google Gemini AI models and API services.",
    },
    {
        "name": "Anthropic Claude",
        "slug": "anthropic-claude",
        "category": "AI",
        "description": "Anthropic Claude AI models and API services.",
    },
    {
        "name": "Brevo",
        "slug": "brevo",
        "category": "EMAIL",
        "description": "Email delivery and communication services.",
    },
    {
        "name": "WhatsApp Business",
        "slug": "whatsapp-business",
        "category": "MESSAGING",
        "description": "WhatsApp Business messaging integration.",
    },
    {
        "name": "Zapier",
        "slug": "zapier",
        "category": "AUTOMATION",
        "description": "Third-party application automation platform.",
    },
    {
        "name": "Make",
        "slug": "make",
        "category": "AUTOMATION",
        "description": "Visual workflow automation platform.",
    },
    {
        "name": "n8n",
        "slug": "n8n",
        "category": "AUTOMATION",
        "description": "Workflow automation and integration platform.",
    },
    {
        "name": "Google Drive",
        "slug": "google-drive",
        "category": "STORAGE",
        "description": "Google Drive cloud storage integration.",
    },
    {
        "name": "Flutterwave",
        "slug": "flutterwave",
        "category": "PAYMENT",
        "description": "Payment processing integration.",
    },
]


class Command(BaseCommand):
    help = "Register the initial BEARILLY integration providers."

    def handle(self, *args, **options):
        created_count = 0
        updated_count = 0

        for provider_data in PROVIDERS:
            _, created = IntegrationProvider.objects.update_or_create(
                slug=provider_data["slug"],
                defaults={
                    **provider_data,
                    "is_available": True,
                },
            )

            if created:
                created_count += 1
            else:
                updated_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Provider catalogue completed. "
                f"Created: {created_count}; updated: {updated_count}."
            )
        )