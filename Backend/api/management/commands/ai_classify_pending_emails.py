from django.core.management.base import BaseCommand
from django.utils import timezone

from api.models import Email, EmailAICategory
from api.services.ai_classifier import classify_email


class Command(BaseCommand):
    help = "Klasificira sve postojeće mailove koji su još nekategorizirani."

    def handle(self, *args, **options):
        qs = Email.objects.filter(
            ai_category=EmailAICategory.UNCATEGORIZED
        ).order_by("created_at")

        processed = 0

        for email in qs:
            result = classify_email(email.subject, email.body)

            email.ai_category = result.category
            email.ai_confidence = result.confidence
            email.ai_summary = result.summary
            email.ai_risk = result.risk
            email.ai_allowed_response = result.allowed_response
            email.ai_processed_at = timezone.now()

            email.save(update_fields=[
                "ai_category",
                "ai_confidence",
                "ai_summary",
                "ai_risk",
                "ai_allowed_response",
                "ai_processed_at",
            ])
            processed += 1

        self.stdout.write(self.style.SUCCESS(f"AI classified {processed} emails"))
