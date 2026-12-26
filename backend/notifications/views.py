from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Notification
from .serializers import NotificationSerializer
from .services import marquer_toutes_lues


def _audience(request):
    return "admin" if request.user.role == "admin" else "student"


def _base_qs(request):
    """Chaque rôle ne voit que les notifications qui lui sont destinées."""
    return Notification.objects.filter(student=request.user, audience=_audience(request))


def _own_notification(request, pk):
    try:
        return _base_qs(request).select_related(
            "demande", "demande__certification", "demande__student",
            "resultat", "resultat__certification", "resultat__student",
        ).get(pk=pk)
    except (Notification.DoesNotExist, ValueError, TypeError):
        return None


def _payload(request):
    qs = _base_qs(request).select_related(
        "demande", "demande__certification", "demande__student",
        "resultat", "resultat__certification", "resultat__student",
    )
    notifications = list(qs[:200])
    return {
        "count": qs.count(),
        "unread_count": qs.filter(lue=False).count(),
        "results": NotificationSerializer(notifications, many=True).data,
    }


@extend_schema(responses=NotificationSerializer(many=True))
class MesNotificationsView(APIView):
    """US24 — consulter, marquer tout comme lu ou supprimer toutes ses notifications (étudiant ou admin)."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        data = _payload(request)
        lue = request.query_params.get("lue")
        if lue in ("true", "false", "1", "0"):
            want_read = lue in ("true", "1")
            data["results"] = [n for n in data["results"] if n["lue"] is want_read]
        type_filter = request.query_params.get("type")
        if type_filter:
            data["results"] = [n for n in data["results"] if n["type"] == type_filter]
        return Response(data)

    def delete(self, request):
        deleted, _ = _base_qs(request).delete()
        return Response({"supprimees": deleted, "unread_count": 0}, status=status.HTTP_200_OK)


class NotificationCountView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"count": _base_qs(request).filter(lue=False).count()})


@extend_schema(responses=NotificationSerializer)
class NotificationDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        notification = _own_notification(request, pk)
        if notification is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(NotificationSerializer(notification).data)

    def patch(self, request, pk):
        notification = _own_notification(request, pk)
        if notification is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        lue = request.data.get("lue", True)
        if not isinstance(lue, bool):
            return Response({"lue": ["Une valeur booléenne est attendue."]},
                            status=status.HTTP_400_BAD_REQUEST)
        notification.lue = lue
        notification.date_lecture = timezone.now() if lue else None
        notification.save(update_fields=["lue", "date_lecture"])
        return Response(NotificationSerializer(notification).data)

    def delete(self, request, pk):
        notification = _own_notification(request, pk)
        if notification is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        notification.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class MarquerToutesLuesView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        modifiees = marquer_toutes_lues(request.user, audience=_audience(request))
        return Response({"modifiees": modifiees, "unread_count": 0})


class SupprimerToutesNotificationsView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request):
        supprimees, _ = _base_qs(request).delete()
        return Response({"supprimees": supprimees, "unread_count": 0})
