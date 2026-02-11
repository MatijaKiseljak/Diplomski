import json
from typing import Any, Dict, Optional

from django.conf import settings
from django.db import transaction

from analytics.models import AnalyticsInsight
from analytics.services.snapshots import AnalyticsSnapshotService


def _has_openai_key() -> bool:
    return bool(getattr(settings, "OPENAI_API_KEY", None) or getattr(settings, "OPENAI_KEY", None))


def _client():
    from openai import OpenAI
    return OpenAI(api_key=getattr(settings, "OPENAI_API_KEY", None) or getattr(settings, "OPENAI_KEY", None))


def _safe_json_loads(raw: str) -> Optional[Dict[str, Any]]:
    """
    Pokušaj parsirati JSON na robustan način:
    1) direktno loads
    2) ako ima teksta okolo, izvuci prvi {...} blok
    Vraća dict ili None.
    """
    if not raw:
        return None

    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else None
    except Exception:
        pass

    start = raw.find("{")
    end = raw.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            data = json.loads(raw[start : end + 1])
            return data if isinstance(data, dict) else None
        except Exception:
            return None

    return None


class AnalyticsInsightService:
    @staticmethod
    def generate_from_snapshot(
        *,
        range_param: str = "30d",
        max_age_hours: int = 24,
        user=None,
    ) -> AnalyticsInsight:
        # 1) Snapshot TTL
        snapshot = AnalyticsSnapshotService.get_or_create_latest(
            range_param=(range_param or "30d").strip().lower() or "30d",
            max_age_hours=max_age_hours,
            source_if_created="auto_insights",
            user=user,
        )

        # 2) Anti-dup + lock:
        #    Ako već postoji insight za ovaj snapshot, NE zovi AI opet.
        with transaction.atomic():
            existing = (
                AnalyticsInsight.objects.select_for_update()
                .filter(range=snapshot.range, snapshot_id=snapshot.id)
                .order_by("-created_at")
                .first()
            )
            if existing:
                return existing

            engine = getattr(settings, "ANALYTICS_AI_ENGINE", "openai")

            # 3) Stub fallback ako nema engine/key
            if engine != "openai" or not _has_openai_key():
                content = {
                    "insights": [
                        {
                            "title": "Stub insight",
                            "detail": "AI engine nije konfiguriran (openai key).",
                            "metric": None,
                        }
                    ],
                    "recommendations": [
                        {
                            "title": "Podesi OPENAI_API_KEY",
                            "detail": "Dodaj API key i uključi ANALYTICS_AI_ENGINE='openai'.",
                        }
                    ],
                    "risks": [],
                }

                return AnalyticsInsight.objects.create(
                    range=snapshot.range,
                    snapshot=snapshot,
                    content=content,
                    ai_meta={"provider": "stub", "engine": engine, "snapshot_id": snapshot.id},
                    created_by=user if user and getattr(user, "is_authenticated", False) else None,
                )

            model = getattr(settings, "ANALYTICS_AI_MODEL", "gpt-4o-mini")
            language = (getattr(settings, "ANALYTICS_AI_LANGUAGE", "hr") or "hr").strip() or "hr"

            payload = {
                "range": snapshot.range,
                "summary": snapshot.summary or {},
                "signals": snapshot.signals or [],
            }

            system = (
                "Ti si analitičar marketing performansi. "
                "Na temelju dobivenih KPI i signala napiši kratki management report. "
                "Vrati striktno JSON u traženom formatu (bez dodatnog teksta)."
            )

            user_msg = (
                f"Jezik: {language}\n"
                "Podaci (JSON):\n"
                f"{json.dumps(payload, ensure_ascii=False)}\n\n"
                "Vrati JSON točno u ovom formatu:\n"
                "{\n"
                '  "insights": [\n'
                '    {"title":"...","detail":"...","metric":"..."}\n'
                "  ],\n"
                '  "recommendations": [\n'
                '    {"title":"...","detail":"..."}\n'
                "  ],\n"
                '  "risks": [\n'
                '    {"title":"...","detail":"..."}\n'
                "  ]\n"
                "}\n"
            )

            resp = _client().responses.create(
                model=model,
                input=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user_msg},
                ],
            )

            raw = (resp.output_text or "").strip()

            data = _safe_json_loads(raw)
            parse_ok = True
            parse_note = None

            if data is None:
                parse_ok = False
                parse_note = "Model nije vratio očekivani JSON; korišten fallback content."
                data = {
                    "insights": [
                        {
                            "title": "AI output parse error",
                            "detail": "Model nije vratio očekivani JSON format. Pogledaj ai_meta.raw_output za detalje.",
                            "metric": None,
                        }
                    ],
                    "recommendations": [],
                    "risks": [],
                }

            ai_meta = {
                "provider": "openai",
                "model": model,
                "response_id": getattr(resp, "id", None),
                "snapshot_id": snapshot.id,
                "language": language,
                "parse_ok": parse_ok,
                "parse_note": parse_note,
                "raw_output": raw[:8000],  # limitiraj zbog DB veličine
            }

            return AnalyticsInsight.objects.create(
                range=snapshot.range,
                snapshot=snapshot,
                content=data or {},
                ai_meta=ai_meta,
                created_by=user if user and getattr(user, "is_authenticated", False) else None,
            )

    @staticmethod
    def get_latest(*, range_param: str = "30d") -> Optional[AnalyticsInsight]:
        rp = (range_param or "30d").strip().lower() or "30d"
        return (
            AnalyticsInsight.objects.filter(range=rp)
            .order_by("-created_at")
            .first()
        )