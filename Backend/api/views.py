from rest_framework.viewsets import ModelViewSet
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from openai import OpenAI

from .models import EmailDraft
from .serializers import EmailDraftSerializer
from django.conf import settings




class EmailDraftViewSet(ModelViewSet):
    queryset = EmailDraft.objects.all()
    serializer_class = EmailDraftSerializer

    @action(detail=True, methods=["post"], url_path="generate-response", url_name="generate-response") # možda treba dodati permission_classes=[IsAuthenticated] 
    def generate_response(self, request, pk=None): #metoda (pogledaj šta sve znači ovo u zagradi)
        client = OpenAI(api_key=settings.OPENAI_API_KEY) #inicijalizacija OpenAI client-a
        email = self.get_object() #dohvaćamo podatke, DRF koristi queryset i pk iz URL-a

        response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages = [
            {"role": "system", "content": "Testiram spajanje DRF-a sa OpenAI API."},
            {"role": "user", "content": "Vrati mi neki tekst s kojim potvrđuješ da je uspješna konekcija."}
        ]
        )
        ai_email_response = response.choices[0].message.content #odgovor koji dobiješ od OpenAI API-a
        email.response =  ai_email_response #request.data.get("response")
        email.save()
        return Response(
        {"poruka": email.response},
        status=status.HTTP_200_OK
        )