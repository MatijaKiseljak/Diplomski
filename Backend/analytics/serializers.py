# analytics/serializers.py
from rest_framework import serializers
from analytics.models import AnalyticsEvent, AnalyticsSnapshot, AnalyticsInsight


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

class AnalyticsSnapshotSerializer(serializers.ModelSerializer):
    class Meta:
        model = AnalyticsSnapshot
        fields = ["id", "range", "summary", "signals", "source", "created_by", "created_at"]
        read_only_fields = ["id", "summary", "signals", "created_by", "created_at"]


class AnalyticsInsightSerializer(serializers.ModelSerializer):
    class Meta:
        model = AnalyticsInsight
        fields = ["id", "range", "snapshot", "content", "ai_meta", "created_by", "created_at"]
        read_only_fields = ["id", "snapshot", "content", "ai_meta", "created_by", "created_at"]