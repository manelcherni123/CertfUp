from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsStudentRole

from .models import STATUTS, ParcoursCertification
from .serializers import CommencerSerializer, ParcoursSerializer
from .services import (
    ParcoursError,
    changer_statut,
    commencer_certification,
    get_available_certification,
)


def _items(user):
    return (
        ParcoursCertification.objects.filter(student=user)
        .select_related("certification")
        .prefetch_related("disponibilites", "plannings")
    )


class MonParcoursView(APIView):
    """GET : mon parcours (en cours / obtenues) · POST : commencer sans planning."""

    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = ParcoursSerializer

    def get(self, request):
        items = _items(request.user)
        statut = request.query_params.get("statut")
        if statut:
            items = items.filter(statut=statut)
        return Response(ParcoursSerializer(items, many=True, context={"request": request}).data)

    def post(self, request):
        certification_id = request.data.get("certification_id")
        if not certification_id:
            return Response({"detail": "Le champ « certification_id » est requis."},
                            status=status.HTTP_400_BAD_REQUEST)
        try:
            certification = get_available_certification(certification_id)
            item, _created = commencer_certification(request.user, certification)
        except ParcoursError as exc:
            return Response({"detail": exc.message, "code": exc.code}, status=exc.status_code)
        return Response(ParcoursSerializer(item, context={"request": request}).data,
                        status=status.HTTP_201_CREATED)


class CommencerCertificationView(APIView):
    """US09/US10/US12 — « Commencer cette certification ».

    1. vérifie la disponibilité et l'absence dans le parcours ;
    2. enregistre la certification dans le parcours ;
    3. enregistre les disponibilités ;
    4. lance la génération du planning (une erreur de génération n'annule pas
       les étapes 2-3 : l'étudiant peut corriger puis réessayer).
    """

    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = CommencerSerializer

    def post(self, request):
        from revision_plans.services import (
            PlanningError,
            enregistrer_disponibilites,
            generer_planning,
        )

        serializer = CommencerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            certification = get_available_certification(data["certification_id"])
            item, _created = commencer_certification(
                request.user, certification,
                date_debut=data.get("date_debut"),
                volume_horaire_estime=data.get("volume_horaire_estime"),
                duree_seance_minutes=data.get("duree_seance_minutes"),
                date_objectif=data.get("date_objectif"),
            )
        except ParcoursError as exc:
            return Response({"detail": exc.message, "code": exc.code}, status=exc.status_code)
        enregistrer_disponibilites(item, data["disponibilites"])
        planning_id, planning_error = None, None
        if data.get("generer_planning", True):
            try:
                plan = generer_planning(item, confirmer=True)
                planning_id = plan.id
            except PlanningError as exc:
                planning_error = exc.as_response()
        item.refresh_from_db()
        return Response(
            {
                "parcours": ParcoursSerializer(item, context={"request": request}).data,
                "planning_id": planning_id,
                "planning_erreur": planning_error,
            },
            status=status.HTTP_201_CREATED,
        )


class MonParcoursItemView(APIView):
    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = ParcoursSerializer

    def _get_own_item(self, request, pk):
        try:
            return _items(request.user).get(pk=pk)
        except (ParcoursCertification.DoesNotExist, ValueError, TypeError):
            return None

    def get(self, request, pk):
        item = self._get_own_item(request, pk)
        if item is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(ParcoursSerializer(item, context={"request": request}).data)

    def patch(self, request, pk):
        item = self._get_own_item(request, pk)
        if item is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        statut = request.data.get("statut")
        if statut not in [code for code, _label in STATUTS]:
            return Response(
                {"detail": "Statut invalide. Valeurs possibles : en_cours, obtenue, abandonnee."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        changer_statut(item, statut)
        return Response(ParcoursSerializer(item, context={"request": request}).data)

    def delete(self, request, pk):
        item = self._get_own_item(request, pk)
        if item is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        item.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(responses=OpenApiTypes.OBJECT)
class AccueilEtudiantView(APIView):
    """Chiffres réels de l'accueil étudiant (pas le tableau de bord complet US17)."""

    permission_classes = [IsAuthenticated, IsStudentRole]

    def get(self, request):
        from exam_requests.models import STATUTS_OUVERTS, DemandeExamen
        from exams.models import TentativeExamen
        from recommendations.models import Recommandation
        from revision_plans.models import SeanceRevision, TacheRevision
        from revision_plans.serializers import SeanceSerializer

        user = request.user
        today = timezone.localdate()
        next_session = (
            SeanceRevision.objects.filter(planning__student=user, planning__statut="actif",
                                          date__gte=today)
            .filter(taches__statut__in=["a_faire", "en_cours"]).distinct()
            .select_related("planning__parcours_certification__certification")
            .prefetch_related("taches__module", "taches__chapitre", "taches__certification",
                              "taches__seance__planning")
            .order_by("date", "ordre").first()
        )
        session_data = None
        if next_session:
            session_data = SeanceSerializer(next_session).data
            cert = next_session.planning.parcours_certification.certification
            session_data["certification"] = {"id": cert.id, "nom": cert.nom, "code": cert.code}
            session_data["parcours_id"] = next_session.planning.parcours_certification_id
        tasks = TacheRevision.objects.filter(seance__planning__student=user)
        return Response({
            "favoris": user.favoris.filter(certification__est_active=True).count(),
            "certifications_en_cours": user.parcours.filter(statut="en_cours").count(),
            "certifications_obtenues": user.parcours.filter(statut="obtenue").count(),
            "taches_terminees": tasks.filter(statut="terminee").count(),
            "taches_aujourdhui": tasks.filter(seance__planning__statut="actif",
                                              date_prevue=today).exclude(statut="terminee").count(),
            "taches_en_retard": tasks.filter(seance__planning__statut="actif",
                                             date_prevue__lt=today).exclude(statut="terminee").count(),
            "tentatives_examen": TentativeExamen.objects.filter(student=user).exclude(
                statut="en_cours").count(),
            "demandes_ouvertes": DemandeExamen.objects.filter(
                student=user, statut__in=STATUTS_OUVERTS).count(),
            "recommandations": Recommandation.objects.filter(student=user).count(),
            "prochaine_seance": session_data,
        })
