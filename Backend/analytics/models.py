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
            # Najčešći pattern za summary/trends:
            models.Index(fields=["source", "event_type", "occurred_at"]),

            # Ako često filtriraš samo po source + time window:
            models.Index(fields=["source", "occurred_at"]),

            # Ako radiš breakdown po event_type u vremenu:
            models.Index(fields=["event_type", "occurred_at"]),

            # Ako radiš drilldown na entitet:
            models.Index(fields=["entity_type", "entity_id"]),
        ]
        ordering = ["-occurred_at", "-id"]

    def __str__(self) -> str:
        return f"{self.source}:{self.event_type} @ {self.occurred_at}"

class AnalyticsSnapshot(models.Model):
    # npr "7d", "30d"
    range = models.CharField(max_length=10, default="7d")

    # summary JSON + signals JSON (zamrznuto stanje)
    summary = models.JSONField(default=dict, blank=True)
    signals = models.JSONField(default=list, blank=True)

    # metadata
    source = models.CharField(max_length=50, default="manual")  # manual / cron / system
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="analytics_snapshots",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["range", "created_at"]),
        ]

    def __str__(self):
        return f"AnalyticsSnapshot({self.range}) @ {self.created_at:%Y-%m-%d %H:%M}"
    

class AnalyticsInsight(models.Model):
    range = models.CharField(max_length=10, default="30d", db_index=True)

    snapshot = models.ForeignKey(
        "analytics.AnalyticsSnapshot",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="insights",
    )

    # struktura koju će AI vratiti (insights/recommendations/risks)
    content = models.JSONField(default=dict, blank=True)

    # audit/meta
    ai_meta = models.JSONField(default=dict, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="analytics_insights",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["range", "created_at"]),
        ]

    def __str__(self):
        return f"AnalyticsInsight({self.range}) @ {self.created_at:%Y-%m-%d %H:%M}"