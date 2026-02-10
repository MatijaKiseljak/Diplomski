from rest_framework.viewsets import ModelViewSet
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status as drf_status
from django.utils import timezone
from rest_framework.views import APIView
from django.conf import settings
from openai import OpenAI
from rest_framework import status

from .models import Email, EmailDraft, EmailStatus
from .serializers import EmailSerializer, EmailDraftSerializer, AnalyzeEmailSerializer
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


class AnalyzeEmailView(APIView):
    """
    POST /api/ai/analyze-email/
    Body: { "email_id": 16 }

    Vraća i sprema:
    - ai_summary
    - ai_suggested_reply (ako postoji) ili response kao fallback
    """

    def post(self, request):
        if not getattr(settings, "AI_ENABLED", False):
            return Response(
                {"detail": "AI je trenutno isključen (AI_ENABLED=false)."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not getattr(settings, "OPENAI_API_KEY", None):
            return Response(
                {"detail": "OPENAI_API_KEY nije postavljen."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = AnalyzeEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email_id = serializer.validated_data["email_id"]

        try:
            mail = Email.objects.get(id=email_id)
        except Email.DoesNotExist:
            return Response(
                {"detail": "Email nije pronađen."},
                status=status.HTTP_404_NOT_FOUND,
            )

        allowed = (getattr(mail, "ai_allowed_response", "") or "").lower()
        if allowed == "none":
            return Response(
                {"detail": "AI odgovor nije dopušten za ovaj mail."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        client = OpenAI(api_key=settings.OPENAI_API_KEY)

        system_text = (
            "Ti si helpdesk agent IT/ecommerce firme. "
            "Napiši kratak sažetak maila i profesionalan predloženi odgovor na hrvatskom. "
            "Ne izmišljaj činjenice. Ako nedostaju ključni podaci, traži ih. "
            "Vrati striktno u formatu:\n"
            "SAZETAK: <jedna do tri rečenice>\n"
            "ODGOVOR: <predloženi odgovor>\n"
        )

        user_text = (
            f"Naslov: {mail.subject}\n"
            f"Pošiljatelj: {mail.sender_email}\n"
            f"Kategorija: {getattr(mail, 'ai_category', None)}\n\n"
            f"Sadržaj:\n{mail.body}\n"
        )

        try:
            resp = client.responses.create(
                model="gpt-4o-mini",
                input=[
                    {"role": "system", "content": system_text},
                    {"role": "user", "content": user_text},
                ],
            )
        except Exception as e:
            return Response(
                {"detail": f"Greška pri pozivu OpenAI: {str(e)}"},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        output_text = getattr(resp, "output_text", "") or ""
        text = output_text.strip()

        summary = ""
        reply = ""

        if "SAZETAK:" in text and "ODGOVOR:" in text:
            part1, part2 = text.split("ODGOVOR:", 1)
            summary = part1.replace("SAZETAK:", "").strip()
            reply = part2.strip()
        else:
            reply = text

        # Spremi u model (ovisno o tome koja polja imaš)
        if hasattr(mail, "ai_summary") and summary:
            mail.ai_summary = summary

        if hasattr(mail, "ai_suggested_reply"):
            mail.ai_suggested_reply = reply
        elif hasattr(mail, "response"):
            mail.response = reply

        mail.save()

        return Response(
            {
                "ai_summary": getattr(mail, "ai_summary", summary) or "",
                "ai_suggested_reply": getattr(mail, "ai_suggested_reply", reply) or "",
                "response": getattr(mail, "response", None),
            },
            status=status.HTTP_200_OK,
        )