from django.conf import settings
from django.db import models





class MarketingContentType(models.TextChoices):
    SUGGESTIONS = "suggestions", "Suggestions"
    EMAIL = "email", "Email"
    PRODUCT_DESCRIPTION = "product_description", "Product description"
    SOCIAL_POST = "social_post", "Social post"
    BLOG = "blog", "Blog"
    AD_COPY = "ad_copy", "Ad copy"
    OTHER = "other", "Other"


class MarketingTone(models.TextChoices):
    FRIENDLY = "friendly", "Friendly"
    PROFESSIONAL = "professional", "Professional"
    SALES = "sales", "Sales"
    SHORT = "short", "Short"
    NEUTRAL = "neutral", "Neutral"


class MarketingStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    APPROVED = "approved", "Approved"
    ARCHIVED = "archived", "Archived"


class MarketingContent(models.Model):
    type = models.CharField(max_length=40, choices=MarketingContentType.choices)
    tone = models.CharField(max_length=40, choices=MarketingTone.choices)

    title = models.CharField(max_length=255, blank=True, default="")
    input_description = models.TextField()

    language = models.CharField(max_length=10, blank=True, default="hr")
    length = models.PositiveIntegerField(null=True, blank=True)

    generated_text = models.TextField()

    status = models.CharField(
        max_length=20,
        choices=MarketingStatus.choices,
        default=MarketingStatus.DRAFT,
    )

    ai_meta = models.JSONField(default=dict, blank=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="marketing_contents",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.type} | {self.tone} | {self.title or 'no-title'}"
