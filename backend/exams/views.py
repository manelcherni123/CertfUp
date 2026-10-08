from django.db.models import Count
from rest_framework import status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import IsAdminRole

from .models import MockExam
from .serializers import (
    MockExamDetailSerializer,
    MockExamListSerializer,
    MockExamWriteSerializer,
)


class MockExamViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsAdminRole]
    # PATCH is intentionally not allowed: PUT fully replaces questions/options.
    http_method_names = ["get", "post", "put", "delete", "head", "options"]

    def get_queryset(self):
        return (
            MockExam.objects.select_related("certification")
            .annotate(nb_questions=Count("questions"))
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
        exam = serializer.save()
        return Response(
            MockExamDetailSerializer(
                exam, context=self.get_serializer_context()
            ).data
        )
