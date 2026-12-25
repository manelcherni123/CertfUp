from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsStudentRole
from ai_engine import recommender
from catalog.models import Certification
from catalog.services import annotate_for_user

from .serializers import RecommandationSerializer
from .services import get_or_refresh


def _payload(request, stored, info, recomputed):
    items = list(stored)
    certs = {c.id: c for c in annotate_for_user(
        Certification.objects.filter(id__in=[r.certification_id for r in items]), request.user)}
    for item in items:
        cert = certs.get(item.certification_id)
        if cert is not None:
            if cert.nb_examens_blancs is None:
                cert.nb_examens_blancs = 0
            item.certification = cert
    return {
        "statut": info["statut"],
        "profil_manquants": info.get("manquants", []),
        "recalculees": recomputed,
        "methode": {
            "version": recommender.MODEL_VERSION,
            "poids": recommender.WEIGHTS,
            "seuil": recommender.MIN_SCORE,
            "description": "Recommandation basée sur le contenu : TF-IDF et similarité "
                           "cosinus (scikit-learn), combinées à des critères pondérés.",
        },
        "date_generation": items[0].date_generation if items else None,
        "results": RecommandationSerializer(items, many=True, context={"request": request}).data,
    }


class MesRecommandationsView(APIView):
    """US09 — consulter (GET) ; US08 — recalculer (POST)."""

    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = RecommandationSerializer

    def get(self, request):
        stored, info, recomputed = get_or_refresh(request.user)
        return Response(_payload(request, stored, info, recomputed))

    def post(self, request):
        stored, info, recomputed = get_or_refresh(request.user, force=True)
        return Response(_payload(request, stored, info, recomputed))
