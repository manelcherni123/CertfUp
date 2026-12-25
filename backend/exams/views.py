from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from django.db.models import Count, OuterRef, Subquery
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminRole, IsStudentRole

from .models import MockExam, Question, TentativeExamen
from .serializers import (
    MockExamDetailSerializer,
    MockExamListSerializer,
    MockExamWriteSerializer,
    ReponsesPayloadSerializer,
    StudentQuestionSerializer,
    TentativeSummarySerializer,
    certification_summary,
)
from .services import (
    ExamError,
    accessible_exams,
    correction_payload,
    exam_stats,
    get_accessible_exam,
    refresh_if_expired,
    save_answers,
    selected_answers,
    start_attempt,
    submit,
)

# ---------------------------------------------------------------------------
# Administration (US07)
# ---------------------------------------------------------------------------


class MockExamViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsAdminRole]
    # PATCH is intentionally not allowed: PUT fully describes questions/options.
    http_method_names = ["get", "post", "put", "delete", "head", "options"]

    def get_queryset(self):
        nb_questions = (
            Question.objects.filter(exam=OuterRef("pk")).order_by().values("exam")
            .annotate(total=Count("id")).values("total")
        )
        nb_attempts = (
            TentativeExamen.objects.filter(examen=OuterRef("pk")).order_by().values("examen")
            .annotate(total=Count("id")).values("total")
        )
        qs = (
            MockExam.objects.select_related("certification")
            .annotate(nb_questions=Subquery(nb_questions), nb_tentatives=Subquery(nb_attempts))
            .order_by("id")
        )
        certification = self.request.query_params.get("certification")
        if certification:
            qs = qs.filter(certification_id=certification)
        search = self.request.query_params.get("search")
        if search:
            qs = qs.filter(titre__icontains=search) | qs.filter(
                certification__nom__icontains=search) | qs.filter(
                certification__code__icontains=search)
        return qs

    def get_serializer_class(self):
        if self.action in ("create", "update"):
            return MockExamWriteSerializer
        if self.action == "retrieve":
            return MockExamDetailSerializer
        return MockExamListSerializer

    def _detail(self, exam, code=status.HTTP_200_OK):
        exam = self.get_queryset().get(pk=exam.pk)
        return Response(MockExamDetailSerializer(exam, context=self.get_serializer_context()).data,
                        status=code)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return self._detail(serializer.save(), status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data)
        serializer.is_valid(raise_exception=True)
        return self._detail(serializer.save())

    @action(detail=True, methods=["post"])
    def publier(self, request, pk=None):
        exam = self.get_object()
        if not exam.questions.exists():
            return Response({"detail": "Ajoutez au moins une question avant de publier."},
                            status=400)
        exam.est_publie = True
        exam.save(update_fields=["est_publie", "updated_at"])
        return self._detail(exam)

    @action(detail=True, methods=["post"])
    def depublier(self, request, pk=None):
        exam = self.get_object()
        exam.est_publie = False
        exam.save(update_fields=["est_publie", "updated_at"])
        return self._detail(exam)


# ---------------------------------------------------------------------------
# Étudiant (US14)
# ---------------------------------------------------------------------------


def exam_public(exam, student):
    return {
        "id": exam.id,
        "titre": exam.titre,
        "consignes": exam.consignes,
        "duree_minutes": exam.duree_minutes,
        "note_reussite": exam.note_reussite,
        "nb_questions": exam.nb_questions,
        "certification": certification_summary(exam.certification),
        "statistiques": exam_stats(student, exam),
    }


def attempt_payload(attempt):
    data = TentativeSummarySerializer(attempt).data
    now = timezone.now()
    data["heure_serveur"] = now
    data["secondes_restantes"] = max(0, int((attempt.date_limite - now).total_seconds()))
    if attempt.statut == "en_cours":
        questions = attempt.examen.questions.prefetch_related("options").order_by("position")
        data["questions"] = StudentQuestionSerializer(questions, many=True).data
        data["reponses"] = {str(k): v for k, v in selected_answers(attempt).items()}
        data["consignes"] = attempt.examen.consignes
    else:
        data["correction"] = correction_payload(attempt)
    return data


@extend_schema(responses=OpenApiTypes.OBJECT)
class MesExamensView(APIView):
    permission_classes = [IsAuthenticated, IsStudentRole]

    def get(self, request):
        exams = accessible_exams(request.user)
        return Response([exam_public(e, request.user) for e in exams])


@extend_schema(responses=OpenApiTypes.OBJECT)
class ExamenDetailView(APIView):
    permission_classes = [IsAuthenticated, IsStudentRole]

    def get(self, request, pk):
        try:
            exam = get_accessible_exam(request.user, pk)
        except ExamError as exc:
            return Response({"detail": exc.message}, status=exc.status_code)
        return Response(exam_public(exam, request.user))


@extend_schema(request=None, responses=OpenApiTypes.OBJECT)
class DemarrerTentativeView(APIView):
    permission_classes = [IsAuthenticated, IsStudentRole]

    def post(self, request, pk):
        try:
            exam = get_accessible_exam(request.user, pk)
        except ExamError as exc:
            return Response({"detail": exc.message}, status=exc.status_code)
        attempt, created = start_attempt(request.user, exam)
        return Response(attempt_payload(attempt),
                        status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


def own_attempt(request, pk):
    try:
        return TentativeExamen.objects.select_related("examen__certification").get(
            pk=pk, student=request.user
        )
    except (TentativeExamen.DoesNotExist, ValueError, TypeError):
        return None


@extend_schema(responses=OpenApiTypes.OBJECT)
class MesTentativesView(APIView):
    permission_classes = [IsAuthenticated, IsStudentRole]

    def get(self, request):
        qs = TentativeExamen.objects.filter(student=request.user).select_related(
            "examen__certification")
        for attempt in qs.filter(statut="en_cours"):
            refresh_if_expired(attempt)
        examen = request.query_params.get("examen")
        if examen:
            qs = qs.filter(examen_id=examen)
        return Response(TentativeSummarySerializer(qs, many=True).data)


@extend_schema(responses=OpenApiTypes.OBJECT)
class TentativeView(APIView):
    permission_classes = [IsAuthenticated, IsStudentRole]

    def get(self, request, pk):
        attempt = own_attempt(request, pk)
        if attempt is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(attempt_payload(refresh_if_expired(attempt)))


class ReponsesTentativeView(APIView):
    """Saves answers while navigating (prevents losing them)."""

    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = ReponsesPayloadSerializer

    def put(self, request, pk):
        attempt = own_attempt(request, pk)
        if attempt is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        payload = ReponsesPayloadSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        try:
            save_answers(attempt, payload.validated_data.get("reponses", []))
        except ExamError as exc:
            return Response({"detail": exc.message}, status=exc.status_code)
        return Response({"enregistrees": True,
                         "reponses": {str(k): v for k, v in selected_answers(attempt).items()}})


class SoumettreTentativeView(APIView):
    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = ReponsesPayloadSerializer

    def post(self, request, pk):
        attempt = own_attempt(request, pk)
        if attempt is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        payload = ReponsesPayloadSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        try:
            attempt = submit(attempt, payload.validated_data.get("reponses"))
        except ExamError as exc:
            return Response({"detail": exc.message}, status=exc.status_code)
        attempt.refresh_from_db()
        return Response(attempt_payload(attempt))
