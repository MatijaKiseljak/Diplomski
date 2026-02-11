from datetime import timedelta

from django.utils import timezone
from django.db.models import Count
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from analytics.models import AnalyticsEvent
from analytics.serializers import AnalyticsEventSerializer


class AnalyticsEventViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AnalyticsEvent.objects.all()
    serializer_class = AnalyticsEventSerializer

    @action(detail=False, methods=["get"], url_path="summary")
    def summary(self, request):
        """
        MVP summary (kasnije ga zamijeniš Snapshot servisom):
        - counts po event_type u zadnjih N dana
        """
        range_param = request.query_params.get("range", "7d").strip().lower()
        days = 7
        if range_param.endswith("d"):
            try:
                days = int(range_param[:-1])
            except ValueError:
                days = 7

        since = timezone.now() - timedelta(days=days)

        rows = (
            AnalyticsEvent.objects.filter(occurred_at__gte=since)
            .values("source", "event_type")
            .annotate(count=Count("id"))
            .order_by("source", "event_type")
        )

        return Response(
            {
                "range": f"{days}d",
                "since": since,
                "totals": list(rows),
            }
        )
