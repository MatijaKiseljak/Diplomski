from django.urls import path, include
from .views import EmailViewSet, EmailDraftViewSet
from rest_framework import routers

router = routers.SimpleRouter()

router.register(r"emails", EmailViewSet, basename="email")
router.register(r"email-drafts", EmailDraftViewSet, basename="emaildraft")

urlpatterns = [
    path("", include(router.urls)),
]