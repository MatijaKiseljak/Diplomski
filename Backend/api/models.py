from django.db import models
from django.utils import timezone
from django.conf import settings
# Create your models here.

class EmailAICategory(models.TextChoices):
    UNCATEGORIZED = "uncategorized", "Nekategorizirano"

    PRODUCT_AVAILABILITY = "product_availability", "Dostupnost artikla"
    QUOTE_REQUEST = "quote_request", "Upit za ponudu / R1"
    BULK_DISCOUNT = "bulk_discount", "Količinski popust"
    PRODUCT_RECOMMENDATION = "product_recommendation", "Savjet / preporuka proizvoda"
    TECHNICAL_PRODUCT_QUESTION = "technical_product_question", "Tehničko pitanje o proizvodu"
    ORDER_PROBLEM = "order_problem", "Problem s narudžbom / webshopom"
    ORDER_STATUS = "order_status", "Status narudžbe / dostava"
    COMPLAINT = "complaint", "Reklamacija / neispravan proizvod"
    RETURN_REQUEST = "return_request", "Povrat / odustanak"
    INVOICE_DOCUMENTATION = "invoice_documentation", "Računi i dokumentacija"
    GENERAL_INQUIRY = "general_inquiry", "Općeniti / nejasni upiti"
    SPAM = "spam", "Spam / nebitni mailovi"
    LEGAL_SENSITIVE = "legal_sensitive", "Pravni / osjetljivi slučajevi (GDPR, prijetnje)"


class EmailAIRisk(models.TextChoices):
    LOW = "low", "Nizak"
    MEDIUM = "medium", "Srednji"
    HIGH = "high", "Visok"
    VERY_HIGH = "very_high", "Vrlo visok"


class EmailAIAllowedResponse(models.TextChoices):
    NONE = "none", "Bez odgovora"
    DRAFT = "draft", "Samo nacrt"
    FULL = "full", "Puni odgovor"

class EmailStatus(models.TextChoices):
    NEW = 'new', 'Novo'
    IN_PROGRESS = 'in_progress', 'U obradi'
    DONE = 'done', 'Riješeno'
    SPAM = 'spam', 'Spam'


class EmailPriority(models.TextChoices):
    LOW = 'low', 'Low'
    NORMAL = 'normal', 'Normal'
    HIGH = 'high', 'High'

class Email(models.Model):
    # --- osnovni podaci ---
    sender_email = models.EmailField()
    recipient_email = models.EmailField()
    subject = models.CharField(max_length=100)
    body = models.TextField()

    received_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    status = models.CharField(
        max_length=20,
        choices=EmailStatus.choices,
        default=EmailStatus.NEW,
    )

    priority = models.CharField(
        max_length=20,
        choices=EmailPriority.choices,
        default=EmailPriority.NORMAL,
    )

    # --- AI analiza ---
    ai_category = models.CharField(
        max_length=50,
        choices=EmailAICategory.choices,
        default=EmailAICategory.UNCATEGORIZED,
    )

    ai_confidence = models.FloatField(
        null=True,
        blank=True,
        help_text="Vrijednost 0..1",
    )

    ai_summary = models.CharField(
        max_length=255,
        null=True,
        blank=True,
    )

    ai_risk = models.CharField(
        max_length=20,
        choices=EmailAIRisk.choices,
        default=EmailAIRisk.LOW,
    )

    ai_allowed_response = models.CharField(
        max_length=10,
        choices=EmailAIAllowedResponse.choices,
        default=EmailAIAllowedResponse.NONE,
    )

    ai_processed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    # --- odgovori ---
    # AI nacrt koji user uređuje
    draft_reply = models.TextField(
        null=True,
        blank=True,
    )

    # finalni odgovor (simulacija slanja)
    response = models.TextField(
        null=True,
        blank=True,
    )

    def __str__(self):
        return f"[{self.id}] {self.subject}"


     # --- ticket / assignment (priprema za korisnike i analitiku) ---
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="assigned_emails",
        help_text="Korisnik kojem je ticket dodijeljen (agent).",
    )

    assigned_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Vrijeme dodjele ticketa agentu.",
    )

    closed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="closed_emails",
        help_text="Korisnik koji je zatvorio ticket.",
    )

    closed_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Vrijeme zatvaranja ticketa.",
    )

class EmailDraft(models.Model):
    email = models.OneToOneField ( # one-to-one relacija na mail
        Email,
        on_delete = models.CASCADE,
        null = True,
        blank = True
    )
    draft_text = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True) #automatski se updatea pri svakom save()
    
    def __str__(self):
        return self.email.subject
    
