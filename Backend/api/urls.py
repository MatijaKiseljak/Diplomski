from django.urls import path, include
from .views import EmailViewSet, EmailDraftViewSet, AnalyzeEmailView
from rest_framework import routers

router = routers.SimpleRouter()

router.register(r"emails", EmailViewSet, basename="email")
router.register(r"email-drafts", EmailDraftViewSet, basename="emaildraft")

urlpatterns = [
    # Router-based endpointi
    path("", include(router.urls)),

    # AI endpoint (ne ide u router jer nije CRUD nad modelom)
    path("ai/analyze-email/", AnalyzeEmailView.as_view(), name="ai-analyze-email"),
]