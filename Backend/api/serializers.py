from rest_framework import serializers
from .models import Email, EmailDraft



class EmailSerializer(serializers.ModelSerializer):
    class Meta:
        model = Email
        fields = [
            # osnovno
            "id",
            "sender_email",
            "recipient_email",
            "subject",
            "body",
            "received_at",
            "created_at",
            "status",
            "priority",

            # AI analiza
            "ai_category",
            "ai_confidence",
            "ai_summary",
            "ai_risk",
            "ai_allowed_response",
            "ai_processed_at",

            # odgovori
            "draft_reply",
            "response",
        ]

        read_only_fields = [
            "id",
            "created_at",
            "ai_processed_at",
        ]

class EmailDraftSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmailDraft
        fields = "__all__"
        read_only_fields = ["email", "created_at", "updated_at"]

class AnalyzeEmailSerializer(serializers.Serializer):
    email_id = serializers.IntegerField()