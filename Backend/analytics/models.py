from django.conf import settings
from django.db import models


class AnalyticsEvent(models.Model):
    """
    Univerzalni event log za Inbox/Marketing.
    entity_id je string da radi i za int i za UUID PK-ove.
    """
    event_type = models.CharField(max_length=64, db_index=True)
    source = models.CharField(max_length=32, db_index=True)  # "inbox" | "marketing" | "system"
    occurred_at = models.DateTimeField(db_index=True)

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="analytics_events",
    )

    entity_type = models.CharField(max_length=32, null=True, blank=True, db_index=True)  # "email" | "marketing_content" ...
    entity_id = models.CharField(max_length=64, null=True, blank=True, db_index=True)

    payload = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["source", "occurred_at"]),
            models.Index(fields=["entity_type", "entity_id"]),
            models.Index(fields=["event_type", "occurred_at"]),
        ]
        ordering = ["-occurred_at", "-id"]

    def __str__(self) -> str:
        return f"{self.source}:{self.event_type} @ {self.occurred_at}"
