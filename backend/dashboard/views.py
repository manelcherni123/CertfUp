from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminRole, IsStudentRole

from .admin_stats import calculer_statistiques_admin
from .services import calculer_statistiques, obtenir_encouragement


@extend_schema(responses=dict)
class TableauDeBordView(APIView):
    """US19 — statistiques réelles du tableau de bord de l'étudiant connecté."""

    permission_classes = [IsAuthenticated, IsStudentRole]

    def get(self, request):
        stats = calculer_statistiques(request.user)
        encouragement, _regenerated = obtenir_encouragement(request.user)
        stats["encouragement"] = encouragement
        return Response(stats)


@extend_schema(responses=dict)
class EncouragementView(APIView):
    """US26 — message personnalisé mis en cache (ou régénéré explicitement)."""

    permission_classes = [IsAuthenticated, IsStudentRole]

    def get(self, request):
        encouragement, _regenerated = obtenir_encouragement(request.user)
        return Response(encouragement)

    def post(self, request):
        encouragement, _regenerated = obtenir_encouragement(request.user, force=True)
        return Response(encouragement)


@extend_schema(responses=dict)
class AdminTableauDeBordView(APIView):
    """US19 — statistiques plateforme réservées aux administrateurs."""

    permission_classes = [IsAuthenticated, IsAdminRole]

    def get(self, request):
        return Response(calculer_statistiques_admin())
