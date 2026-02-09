from rest_framework.viewsets import ModelViewSet
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from openai import OpenAI

from .models import Email, EmailDraft, EmailStatus  
from .serializers import EmailSerializer, EmailDraftSerializer
from django.conf import settings




class EmailViewSet(ModelViewSet):
    serializer_class = EmailSerializer
    queryset = Email.objects.all().order_by('-received_at')
    http_method_names = ['get', 'post', 'patch']

    @action(
        detail=True,
        methods=["post"],
        url_path="generate-draft",
        url_name="generate-draft"
    )
    def generate_draft(self, request, pk=None):
        """
        Generira nacrt odgovora za email.

        Trenutno koristi MOCK generator (bez OpenAI poziva),
        kako bi se moglo normalno razvijati frontend i logika.
        """

        #Dohvati email po ID-u iz URL-a (/emails/<id>/)
        email = self.get_object()

        #(Opcionalno) promijeni status maila kad krene obrada
        if email.status == EmailStatus.NEW:
            email.status = EmailStatus.IN_PROGRESS
            email.save(update_fields=["status"])

        #MOCK GENERIRANJE DRAFTA (bez OpenAI)
        draft_text = (
            "Pozdrav,\n\n"
            f"hvala na Vašem upitu vezanom uz:\n"
            f"\"{email.subject}\".\n\n"
            "Vaš email je zaprimljen i trenutno se obrađuje. "
            "Javit ćemo Vam se s dodatnim informacijama u najkraćem mogućem roku.\n\n"
            "Srdačan pozdrav,\n"
            "Korisnička podrška\n\n"
            "---\n"
            f"Originalni pošiljatelj: {email.sender_email}"
        )

        #Kreiraj draft ako ne postoji, ili ga ažuriraj ako već postoji
        draft, created = EmailDraft.objects.get_or_create(
            email=email
        )

        draft.draft_text = draft_text
        draft.save()

        # Serijaliziraj response
        data = EmailDraftSerializer(draft).data
        data["created"] = created      # info: je li prvi put kreiran
        data["mock"] = True            # jasno označavamo da je mock

        # Vrati response
        return Response(data, status=status.HTTP_200_OK)




class EmailDraftViewSet(ModelViewSet):
    queryset = EmailDraft.objects.all()
    serializer_class = EmailDraftSerializer
    http_method_names = ['get', 'post', 'patch']


