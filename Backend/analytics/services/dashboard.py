from datetime import timedelta
from typing import Any, Dict, Optional

from django.utils import timezone

from analytics.services.snapshots import AnalyticsSnapshotService
from analytics.services.trends import AnalyticsTrendsService
from analytics.services.insights import AnalyticsInsightService


class AnalyticsDashboardService:
    @staticmethod
    def _serialize_insight(insight) -> Dict[str, Any]:
        return {
            "id": insight.id,
            "range": insight.range,
            "snapshot_id": insight.snapshot_id,
            "content": insight.content or {},
            "ai_meta": insight.ai_meta or {},
            "created_at": insight.created_at.isoformat() if insight.created_at else None,
        }

    @staticmethod
    def _empty_trends(*, range_param: str, bucket: str) -> Dict[str, Any]:
        # Stabilan shape za frontend
        return {
            "range": range_param,
            "bucket": bucket,
            "window": {"current": {}, "previous": {}},
            "marketing": {
                "totals": {"generated": 0, "approved": 0, "approval_rate_pct": 0.0},
                "points": [],
            },
        }

    @staticmethod
    def build_dashboard(
        *,
        range_param: str = "30d",
        bucket: str = "day",
        snapshot_max_age_hours: int = 24,
        insight_max_age_hours: int = 24,
        auto_generate_insight: bool = True,
        user=None,
    ) -> Dict[str, Any]:
        bucket_safe = bucket if bucket in ("day", "hour") else "day"

        # U response stavljamo errors (ne rušimo request, ali imamo audit/debug signal)
        errors: Dict[str, str] = {}

        # --- Snapshot (TTL) - dashboard mora uvijek imati snapshot object
        snapshot = None
        try:
            snapshot = AnalyticsSnapshotService.get_or_create_latest(
                range_param=range_param,
                max_age_hours=snapshot_max_age_hours,
                source_if_created="auto_dashboard",
                user=user,
            )
        except Exception as e:
            errors["snapshot"] = str(e)

        snapshot_payload: Dict[str, Any]
        if snapshot:
            snapshot_payload = {
                "id": snapshot.id,
                "range": snapshot.range,
                "source": snapshot.source,
                "created_at": snapshot.created_at.isoformat() if snapshot.created_at else None,
                "summary": snapshot.summary or {},
                "signals": snapshot.signals or [],
            }
        else:
            # fallback shape (frontend neće puknuti)
            snapshot_payload = {
                "id": None,
                "range": range_param,
                "source": "error_fallback",
                "created_at": None,
                "summary": {},
                "signals": [],
            }

        # --- Trends (live) - nikad ne smije crashati dashboard
        try:
            trends = AnalyticsTrendsService.build_marketing_trends(
                range_param=range_param,
                bucket=bucket_safe,
            ) or {}
        except Exception as e:
            errors["trends"] = str(e)
            trends = {}

        if not trends:
            trends = AnalyticsDashboardService._empty_trends(range_param=range_param, bucket=bucket_safe)

        # --- Insight (TTL) - nikad ne smije crashati dashboard
        insight = None
        try:
            insight = AnalyticsInsightService.get_latest(range_param=range_param)
        except Exception as e:
            errors["insight_get_latest"] = str(e)
            insight = None

        should_refresh_insight = False
        if auto_generate_insight:
            if insight is None:
                should_refresh_insight = True
            else:
                # 1) starost
                if insight_max_age_hours and insight_max_age_hours > 0:
                    age_limit = timezone.now() - timedelta(hours=insight_max_age_hours)
                    if insight.created_at and insight.created_at < age_limit:
                        should_refresh_insight = True

                # 2) ako je snapshot refreshan, a insight je vezan uz stari snapshot
                if (
                    not should_refresh_insight
                    and snapshot_payload.get("id") is not None
                    and insight.snapshot_id
                    and insight.snapshot_id != snapshot_payload["id"]
                ):
                    should_refresh_insight = True

        if should_refresh_insight:
            try:
                insight = AnalyticsInsightService.generate_from_snapshot(
                    range_param=range_param,
                    max_age_hours=snapshot_max_age_hours,
                    user=user,
                )
            except Exception as e:
                # zadrži zadnji insight ako postoji; inače ostaje None
                errors["insight_generate"] = str(e)

        insight_payload = AnalyticsDashboardService._serialize_insight(insight) if insight else None

        out = {
            "range": range_param,
            "bucket": bucket_safe,
            "snapshot": snapshot_payload,
            "trends": trends,
            "insight": insight_payload,
        }

        # errors dodaj samo ako postoje (da ne “šumi” u UI)
        if errors:
            out["errors"] = errors

        return out
