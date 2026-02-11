from datetime import timedelta
from typing import Any, Dict, List, Literal, Optional

from django.db.models import Count
from django.db.models.functions import TruncDay, TruncHour
from django.utils import timezone

from analytics.models import AnalyticsEvent


Bucket = Literal["day", "hour"]


class AnalyticsTrendsService:
    @staticmethod
    def _parse_range_days(range_param: str | None) -> int:
        rp = (range_param or "30d").strip().lower()
        if rp.endswith("d"):
            try:
                return int(rp[:-1])
            except ValueError:
                return 30
        return 30

    @staticmethod
    def _bucket_expr(bucket: Bucket):
        return TruncHour("occurred_at") if bucket == "hour" else TruncDay("occurred_at")

    @staticmethod
    def build_marketing_totals_for_window(*, window_from, window_to) -> Dict[str, Any]:
        """
        Totals za zadani vremenski prozor. Ovo koristimo za totals_prev (previous window).
        Vraća isti shape kao marketing.totals.
        """
        base = AnalyticsEvent.objects.filter(
            source="marketing",
            occurred_at__gte=window_from,
            occurred_at__lt=window_to,
        )

        def count_type(event_type: str) -> int:
            return int(base.filter(event_type=event_type).count() or 0)

        totals = {
            "generated": count_type("content_generated"),
            "approved": count_type("content_approved"),
            "archived": count_type("content_archived"),
            "generated_from_suggestion": count_type("content_generated_from_suggestion"),
            "suggestions_generated": count_type("suggestions_generated"),
        }
        totals["approval_rate_pct"] = (
            round((totals["approved"] / totals["generated"]) * 100, 2) if totals["generated"] else 0.0
        )
        return totals

    @staticmethod
    def build_marketing_trends(*, range_param: str | None = "30d", bucket: Bucket = "day") -> Dict[str, Any]:
        days = AnalyticsTrendsService._parse_range_days(range_param)

        now = timezone.now()
        since = now - timedelta(days=days)

        bucket_expr = AnalyticsTrendsService._bucket_expr(bucket)

        # Sve eventove u periodu, bucketirano
        base = (
            AnalyticsEvent.objects
            .filter(source="marketing", occurred_at__gte=since, occurred_at__lt=now)
            .annotate(ts=bucket_expr)
        )

        # Count po bucketu za svaki event_type
        def series_for(event_type: str) -> Dict[str, int]:
            rows = (
                base.filter(event_type=event_type)
                .values("ts")
                .annotate(count=Count("id"))
                .order_by("ts")
            )
            return {(r["ts"].isoformat() if r["ts"] else None): r["count"] for r in rows}

        generated = series_for("content_generated")
        approved = series_for("content_approved")
        archived = series_for("content_archived")
        generated_from_suggestion = series_for("content_generated_from_suggestion")
        suggestions_generated = series_for("suggestions_generated")

        # spoji sve timestampove u jedan set i složi "dense-ish" output
        all_ts = set()
        for s in (generated, approved, archived, generated_from_suggestion, suggestions_generated):
            all_ts.update([k for k in s.keys() if k])

        ts_sorted = sorted(all_ts)

        points: List[Dict[str, Any]] = []
        for ts in ts_sorted:
            g = int(generated.get(ts, 0) or 0)
            a = int(approved.get(ts, 0) or 0)
            ar = int(archived.get(ts, 0) or 0)
            gfs = int(generated_from_suggestion.get(ts, 0) or 0)
            sg = int(suggestions_generated.get(ts, 0) or 0)

            approval_rate = round((a / g) * 100, 2) if g else 0.0

            points.append(
                {
                    "ts": ts,
                    "generated": g,
                    "approved": a,
                    "archived": ar,
                    "generated_from_suggestion": gfs,
                    "suggestions_generated": sg,
                    "approval_rate_pct": approval_rate,
                }
            )

        # totals računaj “točno” iz prozora (ne iz points), da bude robustno i za buduće promjene
        totals = AnalyticsTrendsService.build_marketing_totals_for_window(window_from=since, window_to=now)

        return {
            "range": f"{days}d",
            "bucket": bucket,
            "window": {"from": since.isoformat(), "to": now.isoformat()},
            "marketing": {
                "totals": totals,
                "points": points,
            },
        }
