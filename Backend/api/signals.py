from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from .models import Email, EmailAICategory
from .services.ai_classifier import classify_email


@receiver(post_save, sender=Email)
def classify_email_on_create(sender, instance: Email, created: bool, **kwargs):
    if not created:
        return

    # Ako je već kategoriziran, ne diraj
    if instance.ai_category != EmailAICategory.UNCATEGORIZED:
        return

    def _run():
        result = classify_email(instance.subject, instance.body)

        Email.objects.filter(pk=instance.pk).update(
            ai_category=result.category,
            ai_confidence=result.confidence,
            ai_summary=result.summary,
            ai_risk=result.risk,
            ai_allowed_response=result.allowed_response,
            ai_processed_at=timezone.now(),
        )

    # Okini nakon što se objekt sigurno upiše u bazu
    transaction.on_commit(_run)
