from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsStudentRole
from catalog.services import annotate_for_user
from catalog.models import Certification

from .models import Favori
from .serializers import FavoriCreateSerializer, FavoriSerializer
from .services import FavoriError, ajouter_favori, retirer_favori


def _serialize(request, favoris):
    certs = {
        c.id: c
        for c in annotate_for_user(
            Certification.objects.filter(id__in=[f.certification_id for f in favoris]),
            request.user,
        )
    }
    for favori in favoris:
        favori.certification = certs.get(favori.certification_id, favori.certification)
        if getattr(favori.certification, "nb_examens_blancs", 0) is None:
            favori.certification.nb_examens_blancs = 0
    return FavoriSerializer(favoris, many=True, context={"request": request}).data


class MesFavorisView(APIView):
    """GET : mes favoris · POST : ajouter (idempotent)."""

    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = FavoriSerializer

    def get(self, request):
        favoris = list(
            Favori.objects.filter(student=request.user, certification__est_active=True)
            .select_related("certification")
        )
        return Response({"count": len(favoris), "results": _serialize(request, favoris)})

    def post(self, request):
        payload = FavoriCreateSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        try:
            favori, created = ajouter_favori(request.user, payload.validated_data["certification_id"])
        except FavoriError as exc:
            return Response({"detail": exc.message}, status=exc.status_code)
        data = _serialize(request, [favori])[0]
        return Response(data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class FavoriCertificationView(APIView):
    """GET : vérifier si une certification est en favori · DELETE : la retirer."""

    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = FavoriSerializer

    def get(self, request, certification_id):
        exists = Favori.objects.filter(
            student=request.user, certification_id=certification_id
        ).exists()
        return Response({"certification_id": certification_id, "est_favori": exists})

    def delete(self, request, certification_id):
        if not retirer_favori(request.user, certification_id):
            return Response({"detail": "Cette certification n'est pas dans vos favoris."},
                            status=status.HTTP_404_NOT_FOUND)
        return Response(status=status.HTTP_204_NO_CONTENT)
