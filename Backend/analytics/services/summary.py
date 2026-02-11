# analytics/services/summary.py
from datetime import timedelta
from typing import Dict, Any

from django.utils import timezone

from analytics.models import AnalyticsEvent


class AnalyticsSummaryService:
    @staticmethod
    def parse_range_days(range_param: str | None) -> int:
        rp = (range_param or "7d").strip().lower()
        if rp.endswith("d"):
            try:
                return int(rp[:-1])
            except ValueError:
                return 7
        return 7

    @staticmethod
    def build_summary(*, range_param: str | None = "7d") -> Dict[str, Any]:
        days = AnalyticsSummaryService.parse_range_days(range_param)

        now = timezone.now()
        since = now - timedelta(days=days)
        prev_since = since - timedelta(days=days)

        qs = AnalyticsEvent.objects.filter(occurred_at__gte=since, occurred_at__lt=now)
        prev_qs = AnalyticsEvent.objects.filter(occurred_at__gte=prev_since, occurred_at__lt=since)

        def count(q, event_type: str, source: str = "marketing") -> int:
            return q.filter(source=source, event_type=event_type).count()

        generated = count(qs, "content_generated")
        approved = count(qs, "content_approved")
        archived = count(qs, "content_archived")
        generated_from_suggestion = count(qs, "content_generated_from_suggestion")
        suggestions_generated = count(qs, "suggestions_generated")

        approval_rate = round((approved / generated) * 100, 2) if generated else 0.0

        prev_generated = count(prev_qs, "content_generated")
        prev_approved = count(prev_qs, "content_approved")
        prev_archived = count(prev_qs, "content_archived")
        prev_generated_from_suggestion = count(prev_qs, "content_generated_from_suggestion")

        def pct_change(current: int, previous: int) -> float:
            if previous == 0:
                return 100.0 if current > 0 else 0.0
            return round(((current - previous) / previous) * 100, 2)

        from django.db.models import Count

        def top_payload_field(q, event_type: str, field: str, limit: int = 5):
            key = f"payload__{field}"
            rows = (
                q.filter(source="marketing", event_type=event_type)
                .exclude(**{key: None})
                .values(key)
                .annotate(count=Count("id"))
                .order_by("-count")[:limit]
            )
            return [{"value": r.get(key), "count": r["count"]} for r in rows]

        return {
            "range": f"{days}d",
            "window": {
                "current": {"from": since, "to": now},
                "previous": {"from": prev_since, "to": since},
            },
            "marketing": {
                "generated": generated,
                "approved": approved,
                "archived": archived,
                "generated_from_suggestion": generated_from_suggestion,
                "suggestions_generated": suggestions_generated,
                "approval_rate_pct": approval_rate,
                "breakdown": {
                    "top_types": top_payload_field(qs, "content_generated", "type"),
                    "top_tones": top_payload_field(qs, "content_generated", "tone"),
                    "top_languages": top_payload_field(qs, "content_generated", "language"),
                },
            },
            "delta": {
                "generated_change_pct": pct_change(generated, prev_generated),
                "approved_change_pct": pct_change(approved, prev_approved),
                "archived_change_pct": pct_change(archived, prev_archived),
                "generated_from_suggestion_change_pct": pct_change(
                    generated_from_suggestion, prev_generated_from_suggestion
                ),
            },
        }
