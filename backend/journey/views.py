from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsStudentRole
from catalog.models import Certification

from .models import JourneyItem, STATUTS
from .serializers import JourneyItemSerializer


class MonParcoursView(APIView):
    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = JourneyItemSerializer

    def get(self, request):
        items = JourneyItem.objects.filter(student=request.user).select_related(
            "certification"
        )
        serializer = JourneyItemSerializer(
            items, many=True, context={"request": request}
        )
        return Response(serializer.data)

    def post(self, request):
        certification_id = request.data.get("certification_id")
        if not certification_id:
            return Response(
                {"detail": "Le champ « certification_id » est requis."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            certification = Certification.objects.get(pk=certification_id)
        except (Certification.DoesNotExist, ValueError, TypeError):
            return Response(
                {"detail": "Cette certification n'est pas disponible."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not certification.est_active:
            return Response(
                {"detail": "Cette certification n'est pas disponible."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if JourneyItem.objects.filter(
            student=request.user, certification=certification
        ).exists():
            return Response(
                {"detail": "Cette certification est déjà dans votre parcours."},
                status=status.HTTP_409_CONFLICT,
            )

        item = JourneyItem.objects.create(
            student=request.user, certification=certification
        )
        serializer = JourneyItemSerializer(item, context={"request": request})
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class MonParcoursItemView(APIView):
    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = JourneyItemSerializer

    def _get_own_item(self, request, pk):
        try:
            return request.user.journey_items.get(pk=pk)
        except (JourneyItem.DoesNotExist, ValueError, TypeError):
            return None

    def patch(self, request, pk):
        item = self._get_own_item(request, pk)
        if item is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        statut = request.data.get("statut")
        if statut not in [code for code, _label in STATUTS]:
            return Response(
                {"detail": "Statut invalide. Valeurs possibles : en_cours, "
                           "obtenue, abandonnee."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        item.statut = statut
        item.save()
        serializer = JourneyItemSerializer(item, context={"request": request})
        return Response(serializer.data, status=status.HTTP_200_OK)

    def delete(self, request, pk):
        item = self._get_own_item(request, pk)
        if item is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        item.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
