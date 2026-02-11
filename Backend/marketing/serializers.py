from rest_framework import serializers

from .models import MarketingContent, MarketingContentType, MarketingTone


class MarketingContentSerializer(serializers.ModelSerializer):
    class Meta:
        model = MarketingContent
        fields = [
            "id",
            "type",
            "tone",
            "title",
            "input_description",
            "language",
            "length",
            "generated_text",
            "status",
            "ai_meta",
            "created_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "generated_text", "status", "ai_meta", "created_by", "created_at", "updated_at"]
    def to_representation(self, instance):
        data = super().to_representation(instance)
        meta = data.get("ai_meta") or {}
        if isinstance(meta, dict) and "response_id" in meta:
            data["ai_meta"] = {k: v for k, v in meta.items() if k != "response_id"}
        return data

class MarketingGenerateSerializer(serializers.Serializer):
    type = serializers.ChoiceField(choices=MarketingContentType.choices)
    tone = serializers.ChoiceField(choices=MarketingTone.choices)
    input_description = serializers.CharField()

    title = serializers.CharField(required=False, allow_blank=True, default="")
    language = serializers.CharField(required=False, allow_blank=True, default="hr")
    length = serializers.IntegerField(required=False, allow_null=True, min_value=1)


class MarketingGenerateResponseSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    generated_text = serializers.CharField()
    ai_meta = serializers.JSONField()

    def to_representation(self, instance):
        data = super().to_representation(instance)

        # ai_meta može biti dict; makni response_id iz outputa (ostaje u bazi)
        meta = data.get("ai_meta") or {}
        if isinstance(meta, dict) and "response_id" in meta:
            meta = {k: v for k, v in meta.items() if k != "response_id"}
            data["ai_meta"] = meta

        return data


class MarketingGenerateFromSuggestionSerializer(serializers.Serializer):
    index = serializers.IntegerField(min_value=0)

    type = serializers.ChoiceField(choices=MarketingContentType.choices)
    tone = serializers.ChoiceField(choices=MarketingTone.choices)

    title = serializers.CharField(required=False, allow_blank=True, default="")
    language = serializers.CharField(required=False, default="hr")
    length = serializers.IntegerField(required=False, allow_null=True, min_value=1)