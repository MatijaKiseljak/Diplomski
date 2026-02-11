from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny

from analytics.models import AnalyticsEvent, AnalyticsSnapshot, AnalyticsInsight
from analytics.serializers import AnalyticsEventSerializer, AnalyticsSnapshotSerializer, AnalyticsInsightSerializer
from analytics.services.summary import AnalyticsSummaryService
from analytics.services.signals import AnalyticsSignalEngine
from analytics.services.snapshots import AnalyticsSnapshotService
from analytics.services.trends import AnalyticsTrendsService
from analytics.services.dashboard import AnalyticsDashboardService
from analytics.services.insights import AnalyticsInsightService

class AnalyticsEventViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AnalyticsEvent.objects.all()
    serializer_class = AnalyticsEventSerializer

    @action(detail=False, methods=["get"], url_path="summary")
    def summary(self, request):
        """
        GET /analytics/summary/?range=7d|30d

        Summary logika je u AnalyticsSummaryService da ju mogu koristiti:
        - ovaj endpoint
        - MarketingSignalService (bez HTTP i bez DRF Request objekta)
        """
        data = AnalyticsSummaryService.build_summary(
            range_param=request.query_params.get("range")
        )
        return Response(data)

    @action(detail=False, methods=["get"], url_path="signals")
    def signals(self, request):
        """
        GET /analytics/signals/?range=7d|30d

        Signali se generiraju iz summary-a (koji dolazi iz servisa),
        bez pozivanja self.summary() da izbjegnemo DRF request edge-caseove.
        """
        summary = AnalyticsSummaryService.build_summary(
            range_param=request.query_params.get("range")
        )
        signals = AnalyticsSignalEngine.generate_from_summary(summary)

        return Response(
            {
                "range": summary.get("range"),
                "signals": signals,
            }
        )
    
    @action(detail=False, methods=["get"], url_path="trends")
    def trends(self, request):
        range_param = request.query_params.get("range") or "30d"
        bucket = (request.query_params.get("bucket") or "day").strip().lower()

        if bucket not in ("day", "hour"):
            bucket = "day"

        data = AnalyticsTrendsService.build_marketing_trends(
            range_param=range_param,
            bucket=bucket,  # type: ignore[arg-type]
        )
        return Response(data)
    
    @action(detail=False, methods=["get"], url_path="dashboard")
    def dashboard(self, request):
        range_param = (request.query_params.get("range") or "30d").strip().lower()
        bucket = (request.query_params.get("bucket") or "day").strip().lower()

        data = AnalyticsDashboardService.build_dashboard(
            range_param=range_param,
            bucket=bucket,
            snapshot_max_age_hours=24,
            insight_max_age_hours=24,
            auto_generate_insight=True,
            user=request.user,
        )
        return Response(data)


class AnalyticsSnapshotViewSet(viewsets.ModelViewSet):
    queryset = AnalyticsSnapshot.objects.all().order_by("-created_at")
    serializer_class = AnalyticsSnapshotSerializer

    @action(detail=False, methods=["get"], url_path="latest")
    def latest(self, request):
        range_param = (request.query_params.get("range") or "7d").strip().lower()

        obj = (
            AnalyticsSnapshot.objects
            .filter(range=range_param)
            .order_by("-created_at")
            .first()
        )

        if not obj:
            return Response(
                {"detail": "No snapshot found for this range."},
                status=404
            )

        serializer = self.get_serializer(obj)
        return Response(serializer.data)
    
    @action(detail=False, methods=["post"], url_path="refresh")
    def refresh(self, request):
        range_param = (request.data.get("range") or "30d").strip().lower()
        source = (request.data.get("source") or "manual_refresh").strip() or "manual_refresh"

        obj = AnalyticsSnapshotService.create_snapshot(
            range_param=range_param,
            source=source,
            user=request.user,
        )
        return Response(self.get_serializer(obj).data, status=status.HTTP_201_CREATED)
    

class AnalyticsInsightViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AnalyticsInsight.objects.all()
    serializer_class = AnalyticsInsightSerializer

    @action(detail=False, methods=["post"], url_path="generate")
    def generate(self, request):
        range_param = (request.query_params.get("range") or request.data.get("range") or "30d").strip().lower()
        obj = AnalyticsInsightService.generate_from_snapshot(
            range_param=range_param,
            max_age_hours=24,
            user=request.user,
        )
        return Response(self.get_serializer(obj).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"], url_path="latest")
    def latest(self, request):
        range_param = (request.query_params.get("range") or "30d").strip().lower()
        obj = AnalyticsInsightService.get_latest(range_param=range_param)
        if not obj:
            return Response({"detail": "No insight found for this range."}, status=status.HTTP_404_NOT_FOUND)
        return Response(self.get_serializer(obj).data, status=status.HTTP_200_OK)