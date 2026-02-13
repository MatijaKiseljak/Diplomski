import logging

from django.conf import settings
from django.db.models import Q  # Q omogućuje OR uvjete u QuerySet filterima
from django.utils import timezone
from django.contrib.auth import get_user_model

from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError  # DRF validation greške (400)
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet

from openai import OpenAI

from .models import Email, EmailDraft, EmailStatus
from .serializers import (
    EmailSerializer,
    EmailDraftSerializer,
    AnalyzeEmailSerializer,
    SaveDraftSerializer,
    AssignEmailSerializer,
)
from .services.ai_classifier_rules import classify_email_rules

logger = logging.getLogger(__name__)


class EmailViewSet(ModelViewSet):
    """
    Email API:
    - GET    /api/emails/                      -> list
    - GET    /api/emails/<id>/                 -> retrieve
    - PATCH  /api/emails/<id>/                 -> partial_update (npr. status/priority)
    - POST   /api/emails/<id>/generate-draft/  -> mock draft generator (bez OpenAI)
    - POST   /api/emails/<id>/ai-classify/     -> rule-based klasifikacija (Phase 1)
    - POST   /api/emails/<id>/save-draft/      -> spremanje nacrta
    - POST   /api/emails/<id>/send-reply/      -> simulacija slanja + DONE
    - POST   /api/emails/<id>/close/           -> ručno zatvaranje (DONE)
    """

    serializer_class = EmailSerializer

    # Osnovni queryset za list/retrieve.
    # Order po received_at (najnoviji gore). Ako received_at može biti NULL, to može utjecati na sorting.
    queryset = Email.objects.all().order_by("-received_at")

    # Ograniči metode da ne radi delete/put itd.
    http_method_names = ["get", "post", "patch"]

    def get_queryset(self):
        """
        Omogućuje filtre preko query parametara:

        - ?status=new|in_progress|done|spam
        - ?has_draft=1        (Draftovi tab)
        - ?assigned_to=<id>   (dodijeljeni useru)
        - ?unassigned=1       (nedodijeljeni mailovi)
        """
        qs = super().get_queryset()
        params = self.request.query_params

        # --------------------
        # Draft filter
        # --------------------
        has_draft = params.get("has_draft")
        if has_draft in ["1", "true", "True", "yes"]:
            qs = qs.exclude(
                Q(draft_reply__isnull=True) | Q(draft_reply__exact="")
            )

        # --------------------
        # Assignment filteri
        # --------------------
        assigned_to = params.get("assigned_to")
        if assigned_to:
            qs = qs.filter(assigned_to_id=assigned_to)

        unassigned = params.get("unassigned")
        if unassigned in ["1", "true", "True", "yes"]:
            qs = qs.filter(assigned_to__isnull=True)

        return qs

    @action(detail=True, methods=["post"], url_path="generate-draft", url_name="generate-draft")
    def generate_draft(self, request, pk=None):
        """
        MOCK generator nacrta.

        Bitno: pošto si dogovorio da draft nije poseban entitet nego polje u Email modelu,
        ovaj endpoint puni Email.draft_reply (a ne EmailDraft).
        """
        email = self.get_object()  # dohvat emaila po {id} iz URL-a

        # Ako je email tek pristigao, prelazimo u "obradu"
        if email.status == EmailStatus.NEW:
            email.status = EmailStatus.IN_PROGRESS

        # MOCK tekst nacrta odgovora (bez AI-a)
        draft_text = (
            "Pozdrav,\n\n"
            "Hvala na Vašem upitu vezanom uz:\n"
            f"\"{email.subject}\".\n\n"
            "Vaš email je zaprimljen i trenutno se obrađuje. "
            "Javit ćemo Vam se s dodatnim informacijama u najkraćem mogućem roku.\n\n"
            "Srdačan pozdrav,\n"
            "Korisnička podrška\n\n"
            "--\n"
            f"Originalni pošiljatelj: {email.sender_email}"
        )

        # Spremi nacrt direktno u Email model (jedna istina)
        email.draft_reply = draft_text

        # update_fields: pišemo samo polja koja smo mijenjali (brže i čišće)
        email.save(update_fields=["draft_reply", "status"])

        # Vrati cijeli Email da frontend odmah vidi draft + status
        data = EmailSerializer(email).data
        data["mock"] = True  # oznaka da je rezultat mock

        return Response(data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"], url_path="ai-classify", url_name="ai-classify")
    def ai_classify(self, request, pk=None):
        """
        Phase 1: Rule-based "AI" klasifikacija.
        Sprema ai_* polja u Email i vraća ažurirani Email.
        """
        email = self.get_object()

        # Pozovi rule-based klasifikator (bez OpenAI poziva)
        result = classify_email_rules(email.subject, email.body)

        # Spremi rezultat u model
        email.ai_category = result.category
        email.ai_confidence = result.confidence
        email.ai_summary = result.summary
        email.ai_risk = result.risk
        email.ai_allowed_response = result.allowed_response
        email.ai_processed_at = timezone.now()

        # update_fields: brži update bez diranja ostalih polja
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

        # OBAVEZNO: vrati response (prije ti je falilo u staroj verziji)
        return Response(EmailSerializer(email).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"], url_path="save-draft", url_name="save-draft")
    def save_draft(self, request, pk=None):
        """
        POST /api/emails/{id}/save-draft/
        Body: { "draft_reply": "..." }

        Sprema nacrt u Email.draft_reply i:
        - NEW -> IN_PROGRESS ako draft nije prazan
        - IN_PROGRESS -> NEW ako draft postane prazan
        - DONE/SPAM se ne diraju
        """
        email = self.get_object()

        # Validacija inputa (očekujemo draft_reply)
        serializer = SaveDraftSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Normalizacija: baza ne smije držati whitespace-only
        draft_reply = (serializer.validated_data.get("draft_reply") or "").strip()

        # Upis drafta
        email.draft_reply = draft_reply

        # Zapamti stari status da znamo treba li update_fields uključiti status
        old_status = email.status

        # Status logika vrijedi samo dok email nije završio ili označen kao spam
        if email.status not in [EmailStatus.DONE, EmailStatus.SPAM]:
            if draft_reply == "":
                # Draft obrisan -> vrati u NEW (ali samo ako smo bili u obradi)
                if email.status == EmailStatus.IN_PROGRESS:
                    email.status = EmailStatus.NEW
            else:
                # Draft postoji -> prebacimo NEW -> IN_PROGRESS
                if email.status == EmailStatus.NEW:
                    email.status = EmailStatus.IN_PROGRESS

        # Spremaj samo polja koja su se stvarno promijenila
        update_fields = ["draft_reply"]
        if email.status != old_status:
            update_fields.append("status")

        email.save(update_fields=update_fields)

        return Response(EmailSerializer(email).data, status=status.HTTP_200_OK)

    @action(
        detail=True,
        methods=["post"],
        url_path="send-reply",
        url_name="send-reply",
    )
    def send_reply(self, request, pk=None):
        """
        POST /api/emails/{id}/send-reply/

        Simulacija slanja:
        - response = draft_reply
        - draft_reply = ""
        - status = DONE
        - audit:
            - closed_at = now
            - closed_by = request.user (ako je authenticated)
        """
        email = self.get_object()

        # Spam se ne može "poslati"
        if email.status == EmailStatus.SPAM:
            raise ValidationError({"detail": "Spam email se ne može poslati."})

        # Ako je već riješen, nema smisla ponovno slati
        if email.status == EmailStatus.DONE:
            raise ValidationError({"detail": "Email je već riješen (DONE)."})

        # Mora postojati draft za poslati
        draft_stripped = (email.draft_reply or "").strip()
        if not draft_stripped:
            raise ValidationError({"draft_reply": "Nema nacrta za poslati."})

        # 1) simulacija slanja (response dobije draft, draft se prazni)
        #    čuvamo original formatiranje (ne spremamo strip verziju)
        email.response = email.draft_reply
        email.draft_reply = ""

        # 2) zatvaranje ticketa
        email.status = EmailStatus.DONE
        email.closed_at = timezone.now()

        if request.user and request.user.is_authenticated:
            email.closed_by = request.user

        update_fields = ["response", "draft_reply", "status", "closed_at"]
        if request.user and request.user.is_authenticated:
            update_fields.append("closed_by")

        email.save(update_fields=update_fields)

        return Response(EmailSerializer(email).data, status=status.HTTP_200_OK)


    @action(detail=True, methods=["post"], url_path="close", url_name="close")
    def close_ticket(self, request, pk=None):
        """
        POST /api/emails/{id}/close/

        Ručno zatvaranje ticketa:
        - status = DONE
        - ne dira draft_reply/response
        - upisuje closed_by (ako je request.user auth) i closed_at
        - (opc.) skida assigned_to jer je ticket zatvoren
        """
        email = self.get_object()

        if email.status == EmailStatus.SPAM:
            raise ValidationError({"detail": "Spam email se ne zatvara ručno (SPAM ostaje SPAM)."})

        if email.status == EmailStatus.DONE:
            return Response(EmailSerializer(email).data, status=status.HTTP_200_OK)

        email.status = EmailStatus.DONE
        email.closed_at = timezone.now()

        if getattr(request, "user", None) and request.user.is_authenticated:
            email.closed_by = request.user

        # zatvoren ticket nema aktivnu dodjelu
        email.assigned_to = None
        email.assigned_at = None

        email.save(update_fields=["status", "closed_at", "closed_by", "assigned_to", "assigned_at"])

        return Response(EmailSerializer(email).data, status=status.HTTP_200_OK)
    
    @action(
    detail=True,
    methods=["post"],
    url_path="reopen",
    url_name="reopen",
    )
    def reopen_ticket(self, request, pk=None):
        """
        POST /api/emails/{id}/reopen/

        Reopen zatvorenog ticketa (DONE):

        Default logika:
        - ako draft_reply postoji (nije whitespace) -> IN_PROGRESS
        - ako draft_reply ne postoji -> NEW

        Opcionalno: request body { "mode": "continue" | "new" }
        - continue -> IN_PROGRESS
        - new      -> NEW

        Pravila:
        - SPAM se ne može reopenati
        - Reopen je moguć samo za DONE
        - response se ne dira (ostaje evidencija poslanog)
        """
        email = self.get_object()

        # 1) Zaštite
        if email.status == EmailStatus.SPAM:
            raise ValidationError({"detail": "Spam email se ne može reopenati."})

        if email.status != EmailStatus.DONE:
            raise ValidationError({"detail": "Reopen je moguć samo za DONE emailove."})

        # 2) Mode (opcionalno)
        mode = ((request.data or {}).get("mode") or "").strip().lower()  # "continue" | "new" | ""

        draft_is_blank = not (email.draft_reply or "").strip()

        if mode == "continue":
            next_status = EmailStatus.IN_PROGRESS
        elif mode == "new":
            next_status = EmailStatus.NEW
        else:
            # default pametna logika
            next_status = EmailStatus.NEW if draft_is_blank else EmailStatus.IN_PROGRESS

        # 3) Update samo ako treba
        email.closed_by = None
        email.closed_at = None
        if email.status != next_status:
            email.status = next_status
            email.save(update_fields=["status"])

        return Response(EmailSerializer(email).data, status=status.HTTP_200_OK)
    
    @action(detail=True, methods=["post"], url_path="assign", url_name="assign")
    def assign(self, request, pk=None):
        """
        POST /api/emails/{id}/assign/
        Body: { "user_id": 3 }

        Dodjeljuje ticket korisniku (agentu).
        - assigned_to = user
        - assigned_at = now
        - ako je status NEW -> IN_PROGRESS (ticket je preuzet)
        """
        email = self.get_object()

        serializer = AssignEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        User = get_user_model()
        user_id = serializer.validated_data["user_id"]

        try:
            user = User.objects.get(pk=user_id)
        except User.DoesNotExist:
            raise ValidationError({"user_id": "Korisnik ne postoji."})

        email.assigned_to = user
        email.assigned_at = timezone.now()

        if email.status == EmailStatus.NEW:
            email.status = EmailStatus.IN_PROGRESS

        email.save(update_fields=["assigned_to", "assigned_at", "status"])

        return Response(EmailSerializer(email).data, status=status.HTTP_200_OK)
    
    @action(detail=True, methods=["post"], url_path="unassign", url_name="unassign")
    def unassign(self, request, pk=None):
        """
        POST /api/emails/{id}/unassign/

        Skida dodjelu ticketa.
        - assigned_to = null
        - assigned_at = null
        (status ne diramo automatski)
        """
        email = self.get_object()

        email.assigned_to = None
        email.assigned_at = None
        email.save(update_fields=["assigned_to", "assigned_at"])

        return Response(EmailSerializer(email).data, status=status.HTTP_200_OK)


    def get_queryset(self):
        qs = super().get_queryset()

        has_draft = self.request.query_params.get("has_draft")
        if has_draft in ["1", "true", "True", "yes"]:
            qs = qs.exclude(Q(draft_reply__isnull=True) | Q(draft_reply__exact=""))

        has_response = self.request.query_params.get("has_response")
        if has_response in ["1", "true", "True", "yes"]:
            qs = qs.exclude(Q(response__isnull=True) | Q(response__exact=""))

        status_param = self.request.query_params.get("status")
        if status_param:
            qs = qs.filter(status=status_param)

        return qs


class EmailDraftViewSet(ModelViewSet):
    """
    LEGACY / opcionalno:

    Ako si prešao na draft kao polje u Email modelu (Email.draft_reply),
    ovaj ViewSet više nije potreban i možeš ga kasnije izbaciti.

    EmailDraft API:
    - GET    /api/email-drafts/
    - GET    /api/email-drafts/<id>/
    - PATCH  /api/email-drafts/<id>/
    """
    queryset = EmailDraft.objects.all()
    serializer_class = EmailDraftSerializer
    http_method_names = ["get", "post", "patch"]


class AnalyzeEmailView(APIView):
    """
    POST /api/ai/analyze-email/
    Body: { "email_id": 16 }

    Radi:
    - dohvat emaila
    - provjera dopuštenja (ai_allowed_response)
    - OpenAI poziv (sažetak + predloženi odgovor)
    - parsiranje strogo formatiranog outputa
    - spremanje u polja (ai_summary + ai_suggested_reply/response)
    """

    def post(self, request):
        # 1) Validacija inputa (očekujemo email_id)
        serializer = AnalyzeEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email_id = serializer.validated_data["email_id"]

        # 2) Dohvati email iz baze
        try:
            mail = Email.objects.get(id=email_id)
        except Email.DoesNotExist:
            return Response({"detail": "Email nije pronađen."}, status=status.HTTP_404_NOT_FOUND)

        # 3) Provjera dopuštenja za AI odgovor (ako koristiš to polje)
        allowed = (getattr(mail, "ai_allowed_response", "") or "").lower()
        if allowed == "none":
            return Response(
                {"detail": "AI odgovor nije dopušten za ovaj mail."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 4) Provjera API keya
        api_key = getattr(settings, "OPENAI_API_KEY", None)
        if not api_key:
            return Response(
                {"error": "AI_UNAVAILABLE", "detail": "OPENAI_API_KEY nije postavljen."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        # 5) Kreiraj OpenAI klijenta
        client = OpenAI(api_key=api_key)

        # 6) System prompt: jasne upute + striktan format radi lakšeg parsiranja
        system_text = (
            "Ti si helpdesk agent IT/ecommerce firme. "
            "Napiši kratak sažetak maila i profesionalan predloženi odgovor na hrvatskom. "
            "Ne izmišljaj činjenice. Ako nedostaju ključni podaci, traži ih. "
            "Vrati striktno u formatu:\n"
            "SAZETAK: <jedna do tri rečenice>\n"
            "ODGOVOR: <predloženi odgovor>\n"
        )

        # 7) User prompt: podaci emaila + (opcionalno) ai_category
        user_text = (
            f"Naslov: {mail.subject}\n"
            f"Pošiljatelj: {mail.sender_email}\n"
            f"Kategorija: {getattr(mail, 'ai_category', None)}\n\n"
            f"Sadržaj:\n{mail.body}\n"
        )

        # 8) OpenAI poziv
        try:
            resp = client.responses.create(
                model="gpt-4o-mini",
                input=[
                    {"role": "system", "content": system_text},
                    {"role": "user", "content": user_text},
                ],
            )
        except Exception as e:
            logger.exception("OpenAI call failed")
            return Response(
                {"error": "AI_UPSTREAM_ERROR", "detail": f"Greška pri pozivu OpenAI: {str(e)}"},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        # 9) Izvuci tekst odgovora (Responses API vraća output_text)
        output_text = getattr(resp, "output_text", "") or ""
        text = output_text.strip()

        # 10) Parsiranje striktno formatiranog outputa u summary + reply
        summary = ""
        reply = ""

        if "SAZETAK:" in text and "ODGOVOR:" in text:
            part1, part2 = text.split("ODGOVOR:", 1)
            summary = part1.replace("SAZETAK:", "").strip()
            reply = part2.strip()
        else:
            # Ako model ne ispoštuje format, barem spremi cijeli tekst kao odgovor
            reply = text

        # 11) Spremanje u model (s provjerama atributa)
        update_fields = []

        if hasattr(mail, "ai_summary") and summary:
            mail.ai_summary = summary
            update_fields.append("ai_summary")

        if hasattr(mail, "ai_suggested_reply"):
            mail.ai_suggested_reply = reply
            update_fields.append("ai_suggested_reply")
        elif hasattr(mail, "response"):
            mail.response = reply
            update_fields.append("response")

        # Ako nismo ništa mijenjali, svejedno ne rušimo endpoint
        if update_fields:
            mail.save(update_fields=update_fields)

        # 12) Response prema frontendu
        return Response(
            {
                "ai_summary": getattr(mail, "ai_summary", summary) or "",
                "ai_suggested_reply": getattr(mail, "ai_suggested_reply", reply) or "",
                "response": getattr(mail, "response", None),
            },
            status=status.HTTP_200_OK,
        )


def generate_analytics_insight(metrics: dict) -> str:
    prompt = f"""
    Analiziraj sljedeće poslovne metrike:
    - Ukupno obrađenih poruka: {metrics['total']}
    - Stopa prihvaćanja AI nacrta: {metrics['approval_rate']}%
    - Prosječno vrijeme zatvaranja: {metrics['avg_close_time']} sati

    Generiraj kratke uvide i preporuke.
    """
    return call_llm(prompt) # type: ignore