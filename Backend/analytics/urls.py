# analytics/urls.py
from rest_framework.routers import DefaultRouter
from analytics.views import AnalyticsEventViewSet, AnalyticsSnapshotViewSet, AnalyticsInsightViewSet

router = DefaultRouter()
router.register(r"", AnalyticsEventViewSet, basename="analytics")
router.register(r"snapshots", AnalyticsSnapshotViewSet, basename="analytics-snapshots")
router.register(r"insights", AnalyticsInsightViewSet, basename="analytics-insights")

urlpatterns = router.urls