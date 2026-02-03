from rest_framework.viewsets import ModelViewSet
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from openai import OpenAI

from .models import Email, EmailDraft
from .serializers import EmailSerializer, EmailDraftSerializer
from django.conf import settings

class EmailViewSet(ModelViewSet):
    serializer_class = EmailSerializer
    queryset = Email.objects.all().order_by('-received_at')
    http_method_names = ['get', 'post', 'patch']

    @action(detail=True, methods=["post"], url_path="generate-draft", url_name="generate-draft") # možda treba dodati permission_classes=[IsAuthenticated] 
    def generate_draft(self, request, pk=None): #metoda (pogledaj šta sve znači ovo u zagradi)
        client = OpenAI(api_key=settings.OPENAI_API_KEY) #inicijalizacija OpenAI client-a
        email = self.get_object() #dohvaćamo podatke, DRF koristi queryset i pk iz URL-a

        response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages = [
            {"role": "system", "content": "Testiram spajanje DRF-a sa OpenAI API."},
            {"role": "user", "content": "Vrati mi neki tekst s kojim potvrđuješ da je uspješna konekcija."}
        ]
        )

        ai_text = response.choices[0].message.content
        draft, created = EmailDraft.objects.get_or_create(email=email)
        draft.draft_text = ai_text
        draft.save()

        data = EmailDraftSerializer(draft).data
        data["created"] = created  # informativno: je li draft prvi put kreiran

        return Response(data, status=status.HTTP_200_OK)




class EmailDraftViewSet(ModelViewSet):
    queryset = EmailDraft.objects.all()
    serializer_class = EmailDraftSerializer
    http_method_names = ['get', 'post', 'patch']


