# analytics/urls.py
from rest_framework.routers import DefaultRouter
from analytics.views import AnalyticsEventViewSet

router = DefaultRouter()
router.register(r"analytics", AnalyticsEventViewSet, basename="analytics")

urlpatterns = router.urls