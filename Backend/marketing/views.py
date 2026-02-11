from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import MarketingContent, MarketingStatus, MarketingContentType, MarketingTone
from .serializers import (
    MarketingContentSerializer,
    MarketingGenerateSerializer,
    MarketingGenerateResponseSerializer,
    MarketingGenerateFromSuggestionSerializer,
)
from .services.ai import generate_marketing_content, suggest_marketing_actions

from .services.signals import MarketingSignalService
from analytics.services.events import AnalyticsEventService, TrackContext
from analytics.services.snapshots import AnalyticsSnapshotService


class MarketingContentViewSet(viewsets.ModelViewSet):
    queryset = MarketingContent.objects.all()
    serializer_class = MarketingContentSerializer
    permission_classes = [AllowAny]
    http_method_names = ["get", "post", "head", "options"]

    @action(detail=False, methods=["post"], url_path="generate")
    def generate(self, request):
        in_serializer = MarketingGenerateSerializer(data=request.data)
        in_serializer.is_valid(raise_exception=True)
        payload = in_serializer.validated_data

        payload["length"] = payload.get("length") or 120
        payload["language"] = (payload.get("language") or "hr").strip() or "hr"
        payload["title"] = (payload.get("title") or "").strip()

        result = generate_marketing_content(payload)

        user = request.user if getattr(request, "user", None) and request.user.is_authenticated else None

        obj = MarketingContent.objects.create(
            type=payload["type"],
            tone=payload["tone"],
            title=(payload.get("title") or "").strip(),
            input_description=payload["input_description"],
            language=(payload.get("language") or "hr"),
            length=payload.get("length"),
            generated_text=result["text"],
            ai_meta=result.get("meta") or {},
            status=MarketingStatus.DRAFT,
            created_by=user,
        )

        AnalyticsEventService.track(
            ctx=TrackContext(
                source="marketing",
                actor_id=user.id if user else None,
            ),
            event_type="content_generated",
            entity_type="marketing_content",
            entity_id=str(obj.id),
            payload={
                "type": obj.type,
                "tone": obj.tone,
                "language": obj.language,
                "length": obj.length,
                "status": obj.status,
                "has_title": bool(obj.title),
                "ai_model": (obj.ai_meta or {}).get("model"),
            },
        )

        out = MarketingGenerateResponseSerializer(
            {"id": obj.id, "generated_text": obj.generated_text, "ai_meta": obj.ai_meta}
        )
        return Response(out.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="approve")
    def approve(self, request, pk=None):
        obj = self.get_object()
        old_status = obj.status

        obj.status = MarketingStatus.APPROVED
        obj.save(update_fields=["status", "updated_at"])

        AnalyticsEventService.track(
            ctx=TrackContext(source="marketing", actor_id=request.user.id if request.user.is_authenticated else None),
            event_type="content_status_changed",
            entity_type="marketing_content",
            entity_id=str(obj.id),
            payload={"from": old_status, "to": obj.status},
        )
        AnalyticsEventService.track(
            ctx=TrackContext(source="marketing", actor_id=request.user.id if request.user.is_authenticated else None),
            event_type="content_approved",
            entity_type="marketing_content",
            entity_id=str(obj.id),
            payload={"type": obj.type, "tone": obj.tone, "language": obj.language, "length": obj.length},
        )

        return Response(MarketingContentSerializer(obj, context={"request": request}).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"], url_path="archive")
    def archive(self, request, pk=None):
        obj = self.get_object()
        old_status = obj.status

        obj.status = MarketingStatus.ARCHIVED
        obj.save(update_fields=["status", "updated_at"])

        AnalyticsEventService.track(
            ctx=TrackContext(source="marketing", actor_id=request.user.id if request.user.is_authenticated else None),
            event_type="content_status_changed",
            entity_type="marketing_content",
            entity_id=str(obj.id),
            payload={"from": old_status, "to": obj.status},
        )
        AnalyticsEventService.track(
            ctx=TrackContext(source="marketing", actor_id=request.user.id if request.user.is_authenticated else None),
            event_type="content_archived",
            entity_type="marketing_content",
            entity_id=str(obj.id),
            payload={"type": obj.type, "tone": obj.tone, "language": obj.language},
        )

        return Response(MarketingContentSerializer(obj, context={"request": request}).data, status=status.HTTP_200_OK)

    @action(detail=False, methods=["post"])
    def suggest(self, request):
        language = (request.data.get("language") or "hr").strip() or "hr"
        industry = (request.data.get("industry") or "IT oprema").strip() or "IT oprema"
        range_param = (request.data.get("range") or "30d").strip().lower() or "30d"

        # TTL (npr. 24h) – ako je snapshot star ili ga nema, refresh
        snapshot = AnalyticsSnapshotService.get_or_create_latest(
            range_param=range_param,
            max_age_hours=24,
            source_if_created="auto_marketing",
            user=request.user,
        )

        signals = snapshot.signals or []

        result = suggest_marketing_actions(
            signals=signals,
            payload={
                "language": language,
                "industry": industry,
                "range": range_param,
                "signals_source": "snapshot_ttl",
            },
        )

        user = request.user if request.user.is_authenticated else None

        obj = MarketingContent.objects.create(
            type=MarketingContentType.SUGGESTIONS,
            tone=MarketingTone.NEUTRAL,
            title="AI prijedlozi kampanja",
            input_description="Automatski generirani prijedlozi na temelju analytics snapshot-a (TTL).",
            language=language,
            generated_text="",
            status=MarketingStatus.DRAFT,
            ai_meta={
                **(result.get("meta") or {}),
                "signals_source": "snapshot_ttl",
                "range": range_param,
                "snapshot_id": snapshot.id,
                "snapshot_created_at": snapshot.created_at.isoformat() if snapshot.created_at else None,
                "signals_used": signals,
                "suggestions": result.get("suggestions") or [],
            },
            created_by=user,
        )

        AnalyticsEventService.track(
            ctx=TrackContext(
                source="marketing",
                actor_id=user.id if user else None,
            ),
            event_type="suggestions_generated",
            entity_type="marketing_content",
            entity_id=str(obj.id),
            payload={
                "language": obj.language,
                "range": range_param,
                "signals_source": "snapshot_ttl",
                "snapshot_id": snapshot.id,
                "signals_count": len(signals or []),
                "suggestions_count": len((obj.ai_meta or {}).get("suggestions") or []),
                "ai_model": (obj.ai_meta or {}).get("model"),
            },
        )

        serializer = self.get_serializer(obj)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


    @action(detail=True, methods=["post"])
    def generate_from_suggestion(self, request, pk=None):
        """
        POST /marketing/{id}/generate_from_suggestion/
        {id} mora biti MarketingContent zapis tipa "suggestions".
        Body:
          - index (int) odabir ideje iz ai_meta["suggestions"]
          - type, tone (output format)
          - opcionalno: title, language, length
        """
        parent = self.get_object()

        if parent.type != MarketingContentType.SUGGESTIONS:
            return Response(
                {"detail": "generate_from_suggestion je dopušten samo za type='suggestions'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        data = MarketingGenerateFromSuggestionSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        v = data.validated_data

        suggestions = (parent.ai_meta or {}).get("suggestions") or []
        idx = v["index"]

        if idx < 0 or idx >= len(suggestions):
            return Response(
                {"detail": f"Neispravan index. Dostupno: 0..{max(len(suggestions)-1, 0)}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        s = suggestions[idx] or {}

        # složi “input_description” iz suggestion objekta
        offer = s.get("offer", "")
        reason = s.get("reason", "")
        copy_ideas = s.get("copy_ideas") or []
        channels = s.get("channels") or []

        input_description = (
            "Kampanja (AI suggestion):\n"
            f"- Naslov: {s.get('title', '')}\n"
            f"- Razlog: {reason}\n"
            f"- Ponuda: {offer}\n"
            f"- Kanali: {', '.join(channels) if channels else ''}\n"
            f"- Copy ideje: {', '.join(copy_ideas) if copy_ideas else ''}\n"
        ).strip()

        payload = {
            "type": v["type"],
            "tone": v["tone"],
            "title": (v.get("title") or s.get("title") or "").strip(),
            "language": v.get("language") or parent.language or "hr",
            "length": v.get("length") or 120,
            "input_description": input_description,
        }

        result = generate_marketing_content(payload)

        obj = MarketingContent.objects.create(
            type=v["type"],
            tone=v["tone"],
            title=payload["title"],
            input_description=payload["input_description"],
            language=payload["language"],
            length=payload["length"],
            generated_text=result["text"],
            status=MarketingStatus.DRAFT,
            ai_meta={
                **(result.get("meta") or {}),
                "source": "generate_from_suggestion",
                "suggestion_parent_id": parent.id,
                "suggestion_index": idx,
                "suggestion": s,
            },
            created_by=request.user if request.user.is_authenticated else None,
        )
        AnalyticsEventService.track(
            ctx=TrackContext(source="marketing", actor_id=request.user.id if request.user.is_authenticated else None),
            event_type="content_generated_from_suggestion",
            entity_type="marketing_content",
            entity_id=str(obj.id),
            payload={
                "output_type": obj.type,
                "output_tone": obj.tone,
                "language": obj.language,
                "length": obj.length,
                "parent_id": str(parent.id),
                "suggestion_index": idx,
            },
        )

        return Response(MarketingContentSerializer(obj).data, status=status.HTTP_201_CREATED)