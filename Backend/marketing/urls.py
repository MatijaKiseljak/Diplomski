from rest_framework.routers import DefaultRouter
from .views import MarketingContentViewSet

router = DefaultRouter()
router.register(r"", MarketingContentViewSet, basename="marketing")

urlpatterns = router.urls