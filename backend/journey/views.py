from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsStudentRole
from catalog.models import Certification

from .models import JourneyItem
from .serializers import JourneyItemSerializer


class MonParcoursView(APIView):
    permission_classes = [IsAuthenticated, IsStudentRole]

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
