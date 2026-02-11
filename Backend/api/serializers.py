from rest_framework import serializers
from .models import Email, EmailDraft



class EmailSerializer(serializers.ModelSerializer):
    assigned_to_display = serializers.SerializerMethodField()
    closed_by_display = serializers.SerializerMethodField()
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


            "assigned_to",
            "assigned_at",
            "closed_by",
            "closed_at",
            "assigned_to_display",
            "closed_by_display",  
        ]

        read_only_fields = [
            "id",
            "created_at",
            "ai_processed_at",
            "assigned_at",
            "closed_at",
            "assigned_to_display",
            "closed_by_display",
        ]
    def get_assigned_to_display(self, obj):
        u = getattr(obj, "assigned_to", None)
        if not u:
            return None
        return {
            "id": u.id,
            "username": getattr(u, "username", None),
            "email": getattr(u, "email", None),
        }

    def get_closed_by_display(self, obj):
        u = getattr(obj, "closed_by", None)
        if not u:
            return None
        return {
            "id": u.id,
            "username": getattr(u, "username", None),
            "email": getattr(u, "email", None),
        }
    
class EmailDraftSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmailDraft
        fields = "__all__"
        read_only_fields = ["email", "created_at", "updated_at"]

class AnalyzeEmailSerializer(serializers.Serializer):
    email_id = serializers.IntegerField()


class SaveDraftSerializer(serializers.Serializer):
    draft_reply = serializers.CharField(
        allow_blank=True,
        required=True,
        trim_whitespace=False,
    )

class AssignEmailSerializer(serializers.Serializer):
    user_id = serializers.IntegerField(required=True)