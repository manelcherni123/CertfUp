from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminRole, IsStudentRole
from catalog.models import Certification

from .models import JourneyItem, ExamRequest, STATUTS, STATUTS_DEMANDE
from .serializers import (
    ExamRequestAdminSerializer,
    ExamRequestCreateSerializer,
    ExamRequestSerializer,
    JourneyItemSerializer,
)
from .services import ExamRequestError, create_exam_request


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


# ---------------------------------------------------------------------------
# US15 / US16 — Official certification exam requests
# ---------------------------------------------------------------------------


class MesDemandesView(APIView):
    """List (US15) and create (US16) the student's exam requests."""

    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = ExamRequestSerializer

    def get(self, request):
        requests = ExamRequest.objects.filter(
            student=request.user
        ).select_related("certification")
        serializer = ExamRequestSerializer(requests, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = ExamRequestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            exam_request = create_exam_request(
                student=request.user,
                certification_id=serializer.validated_data["certification_id"],
                message=serializer.validated_data.get("message"),
            )
        except ExamRequestError as exc:
            return Response({"detail": exc.detail}, status=exc.status_code)
        return Response(
            ExamRequestSerializer(exam_request).data,
            status=status.HTTP_201_CREATED,
        )


class MaDemandeDetailView(APIView):
    """Details of one of the student's own exam requests (US15)."""

    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = ExamRequestSerializer

    def get(self, request, pk):
        try:
            exam_request = request.user.exam_requests.select_related(
                "certification"
            ).get(pk=pk)
        except (ExamRequest.DoesNotExist, ValueError, TypeError):
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(ExamRequestSerializer(exam_request).data)


class AdminDemandesView(APIView):
    """List every exam request so administrators can review them (US15/US16)."""

    permission_classes = [IsAuthenticated, IsAdminRole]
    serializer_class = ExamRequestAdminSerializer

    def get(self, request):
        statut = request.query_params.get("statut")
        requests = ExamRequest.objects.select_related(
            "student", "certification"
        ).order_by("-created_at", "id")
        if statut in [code for code, _label in STATUTS_DEMANDE]:
            requests = requests.filter(statut=statut)
        return Response(ExamRequestAdminSerializer(requests, many=True).data)


class AdminDemandeDetailView(APIView):
    """Update the status of an exam request (administrator only)."""

    permission_classes = [IsAuthenticated, IsAdminRole]
    serializer_class = ExamRequestAdminSerializer

    def patch(self, request, pk):
        try:
            exam_request = ExamRequest.objects.select_related(
                "student", "certification"
            ).get(pk=pk)
        except (ExamRequest.DoesNotExist, ValueError, TypeError):
            return Response(status=status.HTTP_404_NOT_FOUND)

        serializer = ExamRequestAdminSerializer(
            exam_request, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        statut = serializer.validated_data.get("statut")

        if statut is not None:
            exam_request.statut = statut
            exam_request.decide_le = (
                timezone.now() if statut in ("acceptee", "refusee") else None
            )
        if "motif_decision" in serializer.validated_data:
            exam_request.motif_decision = serializer.validated_data["motif_decision"]

        exam_request.save()
        return Response(ExamRequestAdminSerializer(exam_request).data)
