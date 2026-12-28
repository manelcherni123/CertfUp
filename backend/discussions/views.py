from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .permissions import IsStudentOrAdminRole
from .serializers import MessageSerializer
from .services import certification_accessible, derniers_messages, mes_canaux


class MessagesCertificationView(APIView):
    """GET : lire la discussion d'une certification · POST : publier un message."""

    permission_classes = [IsAuthenticated, IsStudentOrAdminRole]
    serializer_class = MessageSerializer

    def get(self, request, certification_id):
        certification = certification_accessible(request.user, certification_id)
        avant = request.query_params.get("avant")
        if avant is not None:
            if not (avant.isascii() and avant.isdigit() and len(avant) <= 18):
                raise ValidationError({"avant": "Identifiant de message invalide."})
            avant = int(avant)
        messages, a_plus = derniers_messages(certification, avant)
        data = MessageSerializer(messages, many=True, context={"request": request}).data
        return Response({"a_plus": a_plus, "results": data})

    def post(self, request, certification_id):
        certification = certification_accessible(request.user, certification_id)
        serializer = MessageSerializer(
            data=request.data, context={"request": request, "certification": certification}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save(auteur=request.user, certification=certification)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class MesCanauxView(APIView):
    """Liste des canaux de discussion de l'utilisateur (dernier message par certification)."""

    permission_classes = [IsAuthenticated, IsStudentOrAdminRole]

    def get(self, request):
        return Response({"results": mes_canaux(request.user)})