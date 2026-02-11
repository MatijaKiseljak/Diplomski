from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, Optional

from django.utils import timezone

from analytics.models import AnalyticsEvent


@dataclass(frozen=True)
class TrackContext:
    source: str  # "inbox" | "marketing" | "system"
    actor_id: Optional[int] = None  # FK id usera (ako postoji)


class AnalyticsEventService:
    @staticmethod
    def track(
        *,
        ctx: TrackContext,
        event_type: str,
        occurred_at: Optional[datetime] = None,
        entity_type: Optional[str] = None,
        entity_id: Optional[str] = None,
        payload: Optional[Dict[str, Any]] = None,
    ) -> AnalyticsEvent:
        if occurred_at is None:
            occurred_at = timezone.now()

        ev = AnalyticsEvent.objects.create(
            source=ctx.source,
            actor_id=ctx.actor_id,
            event_type=event_type,
            occurred_at=occurred_at,
            entity_type=entity_type,
            entity_id=entity_id,
            payload=payload or {},
        )
        return ev
