from django.db.models import Count, OuterRef, Prefetch, Subquery
from rest_framework import status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminRole, IsStudentRole

from .models import ExamAttempt, MockExam, Option, Question
from .serializers import (
    AttemptCorrectionSerializer,
    AttemptStartSerializer,
    AttemptSummarySerializer,
    MockExamDetailSerializer,
    MockExamListSerializer,
    MockExamWriteSerializer,
    StudentMockExamDetailSerializer,
    StudentMockExamListSerializer,
    SubmitAnswersSerializer,
)
from .services import ExamWorkflowError, get_or_create_attempt, submit_attempt


class MockExamViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsAdminRole]
    # PATCH is intentionally not allowed: PUT fully replaces questions/options.
    http_method_names = ["get", "post", "put", "delete", "head", "options"]

    def get_queryset(self):
        # Correlated subquery instead of annotate(Count) + select_related to keep
        # the question count independent from the certification text columns.
        nb_questions = (
            Question.objects.filter(exam=OuterRef("pk"))
            .order_by()
            .values("exam")
            .annotate(total=Count("id"))
            .values("total")
        )
        return (
            MockExam.objects.select_related("certification")
            .annotate(nb_questions=Subquery(nb_questions))
            .order_by("id")
        )

    def get_serializer_class(self):
        if self.action in ("create", "update"):
            return MockExamWriteSerializer
        if self.action == "retrieve":
            return MockExamDetailSerializer
        return MockExamListSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        exam = serializer.save()
        return Response(
            MockExamDetailSerializer(
                exam, context=self.get_serializer_context()
            ).data,
            status=status.HTTP_201_CREATED,
        )

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        exam = self.get_queryset().get(pk=instance.pk)
        return Response(
            MockExamDetailSerializer(
                exam, context=self.get_serializer_context()
            ).data
        )


# ---------------------------------------------------------------------------
# US14 — Student mock-exam workflow
# ---------------------------------------------------------------------------


def _available_exams_queryset():
    """Active mock exams (certification active), with their question count."""
    nb_questions = (
        Question.objects.filter(exam=OuterRef("pk"))
        .order_by()
        .values("exam")
        .annotate(total=Count("id"))
        .values("total")
    )
    return (
        MockExam.objects.filter(certification__est_active=True)
        .select_related("certification")
        .annotate(nb_questions=Subquery(nb_questions))
        .order_by("id")
    )


def _exam_with_questions(pk):
    """Active exam with questions and options eagerly loaded, or ``None``."""
    return (
        _available_exams_queryset()
        .filter(pk=pk)
        .prefetch_related(
            Prefetch("questions", queryset=Question.objects.order_by("position", "id")),
            Prefetch(
                "questions__options",
                queryset=Option.objects.order_by("position", "id"),
            ),
        )
        .first()
    )


def _get_own_attempt(user, pk):
    try:
        return user.exam_attempts.select_related("exam").get(pk=pk)
    except (ExamAttempt.DoesNotExist, ValueError, TypeError):
        return None


class StudentMockExamListView(APIView):
    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = StudentMockExamListSerializer

    def get(self, request):
        exams = _available_exams_queryset()
        serializer = StudentMockExamListSerializer(exams, many=True)
        return Response(serializer.data)


class StudentMockExamDetailView(APIView):
    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = StudentMockExamDetailSerializer

    def get(self, request, pk):
        exam = _exam_with_questions(pk)
        if exam is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(StudentMockExamDetailSerializer(exam).data)


class StudentAttemptStartView(APIView):
    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = AttemptStartSerializer

    def post(self, request, pk):
        exam = _exam_with_questions(pk)
        if exam is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        try:
            attempt = get_or_create_attempt(request.user, exam)
        except ExamWorkflowError as exc:
            return Response(
                {"detail": exc.detail}, status=exc.status_code
            )
        return Response(
            AttemptStartSerializer(attempt).data, status=status.HTTP_201_CREATED
        )


class StudentAttemptSubmitView(APIView):
    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = SubmitAnswersSerializer

    def post(self, request, pk):
        attempt = _get_own_attempt(request.user, pk)
        if attempt is None:
            return Response(status=status.HTTP_404_NOT_FOUND)

        serializer = SubmitAnswersSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            submit_attempt(attempt, serializer.validated_data["answers"])
        except ExamWorkflowError as exc:
            return Response({"detail": exc.detail}, status=exc.status_code)

        return Response(AttemptCorrectionSerializer(attempt).data)


class StudentAttemptDetailView(APIView):
    """Correction of a submitted attempt (own attempts only)."""

    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = AttemptCorrectionSerializer

    def get(self, request, pk):
        attempt = _get_own_attempt(request.user, pk)
        if attempt is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if attempt.statut != "termine":
            return Response(
                {"detail": "Cette tentative n'est pas encore soumise."},
                status=status.HTTP_409_CONFLICT,
            )
        return Response(AttemptCorrectionSerializer(attempt).data)


class StudentAttemptListView(APIView):
    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = AttemptSummarySerializer

    def get(self, request):
        attempts = (
            request.user.exam_attempts.select_related("exam__certification")
            .filter(statut="termine")
            .order_by("-submitted_at", "id")
        )
        return Response(AttemptSummarySerializer(attempts, many=True).data)
