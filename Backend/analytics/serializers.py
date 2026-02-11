# analytics/serializers.py
from rest_framework import serializers
from analytics.models import AnalyticsEvent


class AnalyticsEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = AnalyticsEvent
        fields = [
            "id",
            "event_type",
            "source",
            "occurred_at",
            "actor",
            "entity_type",
            "entity_id",
            "payload",
            "created_at",
        ]