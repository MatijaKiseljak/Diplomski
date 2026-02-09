from rest_framework import serializers
from .models import Email, EmailDraft



class EmailSerializer(serializers.ModelSerializer):
    class Meta:
        model = Email
        fields = "__all__"
        read_only_fields = [
            "sender_email",
            "recipient_email",
            "subject",
            "body",
            "received_at",
            "created_at",
            # AI polja su read-only za front u Phase 1 (mijenja ih AI endpoint)
            "ai_category",
            "ai_confidence",
            "ai_summary",
            "ai_risk",
            "ai_allowed_response",
            "ai_processed_at",
        ]


class EmailDraftSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmailDraft
        fields = "__all__"
        read_only_fields = ["email", "created_at", "updated_at"]