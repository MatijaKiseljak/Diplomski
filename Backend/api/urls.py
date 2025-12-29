from django.urls import path
from .views import EmailDraftViewSet
from rest_framework import routers

router = routers.SimpleRouter()

router.register("posts", EmailDraftViewSet)

urlpatterns = router.urls