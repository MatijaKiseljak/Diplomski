from rest_framework.viewsets import ModelViewSet
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status as drf_status
from django.utils import timezone

from .models import Email, EmailDraft, EmailStatus
from .serializers import EmailSerializer, EmailDraftSerializer
from .services.ai_classifier_rules import classify_email_rules
#from .services.ai_classifier import classify_email_hybrid as classify_email

class EmailViewSet(ModelViewSet):
    """
    Email API:
    - GET /api/emails/               -> list
    - GET /api/emails/<id>/          -> retrieve
    - PATCH /api/emails/<id>/        -> partial_update (npr. status/priority)
    - POST /api/emails/              -> create (ako ga koristiš)
    - POST /api/emails/<id>/generate-draft/ -> mock draft generator
    - POST /api/emails/<id>/ai-classify/    -> Phase 1: rule-based AI klasifikacija
    """

    serializer_class = EmailSerializer
    queryset = Email.objects.all().order_by("-received_at")
    http_method_names = ["get", "post", "patch"]

    @action(
        detail=True,
        methods=["post"],
        url_path="generate-draft",
        url_name="generate-draft",
    )
    def generate_draft(self, request, pk=None):
        """
        Generira nacrt odgovora za email.

        Trenutno koristi MOCK generator (bez OpenAI poziva),
        kako bi se moglo normalno razvijati frontend i logika.
        """
        # Dohvati email po ID-u iz URL-a (/emails/<id>/)
        email = self.get_object()

        # (Opcionalno) promijeni status maila kad krene obrada
        if email.status == EmailStatus.NEW:
            email.status = EmailStatus.IN_PROGRESS
            email.save(update_fields=["status"])

        # MOCK GENERIRANJE DRAFTA (bez OpenAI)
        draft_text = (
            "Pozdrav,\n\n"
            f"Hvala na Vašem upitu vezanom uz:\n"
            f"\"{email.subject}\".\n\n"
            "Vaš email je zaprimljen i trenutno se obrađuje. "
            "Javit ćemo Vam se s dodatnim informacijama u najkraćem mogućem roku.\n\n"
            "Srdačan pozdrav,\n"
            "Korisnička podrška\n\n"
            "--\n"
            f"Originalni pošiljatelj: {email.sender_email}"
        )

        # Kreiraj draft ako ne postoji, ili ga ažuriraj ako već postoji
        draft, created = EmailDraft.objects.get_or_create(email=email)

        draft.draft_text = draft_text
        draft.save()

        # Serijaliziraj response
        data = EmailDraftSerializer(draft).data
        data["created"] = created  # info: je li prvi put kreiran
        data["mock"] = True        # jasno označavamo da je mock

        return Response(data, status=drf_status.HTTP_200_OK)

    @action(
        detail=True,
        methods=["post"],
        url_path="ai-classify",
        url_name="ai-classify",
    )
    def ai_classify(self, request, pk=None):
        """
        Phase 1: AI klasifikacija (rule-based).
        Sprema ai_* polja u Email i vraća updated Email.
        """
        email = self.get_object()

        result = classify_email(email.subject, email.body)

        email.ai_category = result.category
        email.ai_confidence = result.confidence
        email.ai_summary = result.summary
        email.ai_risk = result.risk
        email.ai_allowed_response = result.allowed_response
        email.ai_processed_at = timezone.now()

        email.save(
            update_fields=[
                "ai_category",
                "ai_confidence",
                "ai_summary",
                "ai_risk",
                "ai_allowed_response",
                "ai_processed_at",
            ]
        )

        return Response(EmailSerializer(email).data, status=drf_status.HTTP_200_OK)


class EmailDraftViewSet(ModelViewSet):
    """
    EmailDraft API:
    - GET /api/email-drafts/
    - GET /api/email-drafts/<id>/
    - PATCH /api/email-drafts/<id>/
    - POST /api/email-drafts/ (ako ga koristiš)
    """
    queryset = EmailDraft.objects.all()
    serializer_class = EmailDraftSerializer
    http_method_names = ["get", "post", "patch"]