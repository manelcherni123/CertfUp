from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsStudentRole

from .models import RevisionTask
from .serializers import RevisionTaskSerializer


class MesTachesRevisionView(APIView):
    """List the authenticated student's revision tasks (US13)."""

    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = RevisionTaskSerializer

    def get(self, request):
        tasks = RevisionTask.objects.filter(student=request.user).select_related(
            "certification"
        )
        serializer = RevisionTaskSerializer(tasks, many=True)
        return Response(serializer.data)


class MaTacheRevisionView(APIView):
    """Toggle the completion status of one of the student's own tasks (US13)."""

    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = RevisionTaskSerializer

    def _get_own_task(self, request, pk):
        try:
            return request.user.revision_tasks.get(pk=pk)
        except (RevisionTask.DoesNotExist, ValueError, TypeError):
            return None

    def patch(self, request, pk):
        task = self._get_own_task(request, pk)
        if task is None:
            return Response(status=status.HTTP_404_NOT_FOUND)

        if "est_terminee" not in request.data:
            return Response(
                {"detail": "Le champ « est_terminee » est requis."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        est_terminee = request.data["est_terminee"]
        if not isinstance(est_terminee, bool):
            return Response(
                {"detail": "Le champ « est_terminee » doit être un booléen."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        task.est_terminee = est_terminee
        task.terminee_le = timezone.now() if est_terminee else None
        task.save(update_fields=["est_terminee", "terminee_le", "updated_at"])

        serializer = RevisionTaskSerializer(task)
        return Response(serializer.data, status=status.HTTP_200_OK)
