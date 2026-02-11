from analytics.models import AnalyticsSnapshot
from analytics.services.summary import AnalyticsSummaryService
from analytics.services.signals import AnalyticsSignalEngine

from datetime import date, datetime
from decimal import Decimal
from typing import Any
from typing import Optional
from django.utils import timezone
from datetime import timedelta


def _json_safe(value: Any) -> Any:
    """
    Rekurzivno pretvara Python objekte u JSON-serializable vrijednosti.
    - datetime/date -> ISO string
    - Decimal -> float
    - dict/list -> rekuzivno
    """
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, dict):
        return {k: _json_safe(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_json_safe(v) for v in value]
    return value


class AnalyticsSnapshotService:
    @staticmethod
    def get_latest(range_param: str = "30d") -> Optional[AnalyticsSnapshot]:
        return (
            AnalyticsSnapshot.objects
            .filter(range=range_param)
            .order_by("-created_at")
            .first()
        )

    @staticmethod
    def create_snapshot(*, range_param: str = "7d", source: str = "manual", user=None) -> AnalyticsSnapshot:
        summary = AnalyticsSummaryService.build_summary(range_param=range_param)
        signals = AnalyticsSignalEngine.generate_from_summary(summary)

        # ako već koristiš _json_safe, koristi njega (bitno zbog datetimes)
        summary_safe = _json_safe(summary)
        signals_safe = _json_safe(signals)

        return AnalyticsSnapshot.objects.create(
            range=summary_safe.get("range") or range_param,
            summary=summary_safe,
            signals=signals_safe,
            source=source,
            created_by=user if user and getattr(user, "is_authenticated", False) else None,
        )

    @staticmethod
    def get_or_create_latest(
        *,
        range_param: str = "30d",
        max_age_hours: int = 24,
        source_if_created: str = "auto",
        user=None,
    ) -> AnalyticsSnapshot:
        """
        Vrati latest snapshot za range.
        Ako ne postoji ili je stariji od max_age_hours -> kreiraj novi.
        """
        obj = AnalyticsSnapshotService.get_latest(range_param=range_param)

        if obj is None:
            return AnalyticsSnapshotService.create_snapshot(
                range_param=range_param,
                source=source_if_created,
                user=user,
            )

        if max_age_hours is not None and max_age_hours > 0:
            age_limit = timezone.now() - timedelta(hours=max_age_hours)
            if obj.created_at < age_limit:
                return AnalyticsSnapshotService.create_snapshot(
                    range_param=range_param,
                    source=source_if_created,
                    user=user,
                )

        return obj