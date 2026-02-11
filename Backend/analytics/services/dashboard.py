from datetime import timedelta
from typing import Any, Dict

from django.utils import timezone
from django.utils.dateparse import parse_datetime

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
                # NOTE: totals_prev je NULL jer bez realnih podataka ne želimo krivi delta
                "totals_prev": None,
                "points": [],
            },
        }

    @staticmethod
    def _parse_iso_dt(value: Any):
        """
        Snapshot summary window najčešće sadrži ISO string.
        parse_datetime podržava timezone u stringu; ako nema TZ, Django može vratiti naive dt.
        """
        if not value:
            return None
        if hasattr(value, "tzinfo"):
            return value
        if isinstance(value, str):
            return parse_datetime(value)
        return None

    @staticmethod
    def _compute_marketing_totals_prev_from_window(
        *,
        trends: Dict[str, Any],
        snapshot_summary: Dict[str, Any],
        errors: Dict[str, str],
    ):
        """
        Pokušaj izračuna totals_prev pomoću prethodnog windowa.
        Ovo je namjerno "soft": ako TrendsService nema odgovarajuću metodu, vraćamo None.

        Očekivani output: dict s istim ključevima kao totals (generated, approved, ...),
        ili None ako nije moguće izračunati.
        """
        try:
            window = (snapshot_summary or {}).get("window") or {}
            prev = window.get("previous") or {}

            prev_from = AnalyticsDashboardService._parse_iso_dt(prev.get("from"))
            prev_to = AnalyticsDashboardService._parse_iso_dt(prev.get("to"))

            if not prev_from or not prev_to:
                return None

            # Preferiraj metodu koja računa totals za zadani prozor (ako postoji).
            # Nazive držimo fleksibilnima da ne moraš točno po ovom imenovati.
            candidates = [
                "build_marketing_totals_for_window",
                "build_marketing_totals",
                "get_marketing_totals_for_window",
                "get_marketing_totals",
                "compute_marketing_totals_for_window",
                "compute_marketing_totals",
            ]

            fn = None
            for name in candidates:
                maybe = getattr(AnalyticsTrendsService, name, None)
                if callable(maybe):
                    fn = maybe
                    break

            if not fn:
                return None

            # Pokušaj poziva s najčešćim potpisima (kwargs).
            # Ako tvoja metoda prima drugačije, samo uskladi ovdje.
            try:
                return fn(window_from=prev_from, window_to=prev_to)
            except TypeError:
                pass

            try:
                return fn(from_dt=prev_from, to_dt=prev_to)
            except TypeError:
                pass

            try:
                return fn(start=prev_from, end=prev_to)
            except TypeError:
                pass

            # Ako ništa ne odgovara, odustani bez rušenja.
            return None

        except Exception as e:
            errors["trends_totals_prev"] = str(e)
            return None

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
        else:
            # ✅ Dodaj totals_prev u marketing (ako možemo izračunati)
            # Ne koristimo nule kao fallback jer bi delta izgledao “realno” a bio bi kriv.
            marketing = trends.get("marketing") or {}
            totals_prev = AnalyticsDashboardService._compute_marketing_totals_prev_from_window(
                trends=trends,
                snapshot_summary=snapshot_payload.get("summary") or {},
                errors=errors,
            )

            # Stabiliziraj shape (frontend očekuje totals_prev key)
            marketing["totals_prev"] = totals_prev
            trends["marketing"] = marketing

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
