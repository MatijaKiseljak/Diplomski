from rest_framework.viewsets import ModelViewSet
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status

from .models import EmailDraft
from .serializers import EmailDraftSerializer

class EmailDraftViewSet(ModelViewSet):
    queryset = EmailDraft.objects.all()
    serializer_class = EmailDraftSerializer

    @action(detail=True, methods=["post"], url_path="generate-response", url_name="generate-response") # možda treba dodati permission_classes=[IsAuthenticated] 
    def generate_response(self, request, pk=None): #metoda (pogledaj šta sve znači ovo u zagradi)
        email = self.get_object() #dohvaćamo podatke, DRF koristi queryset i pk iz URL-a
        email.response = request.data.get("response")
        email.save()
        return Response(
        {"poruka": email.response},
        status=status.HTTP_200_OK
        )