from django.db.models import Prefetch
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsStudentRole
from journey.models import ParcoursCertification
from journey.serializers import DisponibiliteInputSerializer, validate_disponibilites

from .models import PlanningRevision, SeanceRevision, TacheRevision
from .serializers import PlanningSerializer, TacheSerializer, TacheStatutSerializer
from .services import (
    PlanningError,
    active_planning,
    changer_statut_tache,
    enregistrer_disponibilites,
    generer_planning,
    needs_replan_on_open,
    progression_parcours,
    replanifier,
)


def own_parcours(request, pk):
    try:
        return ParcoursCertification.objects.select_related("certification").get(
            pk=pk, student=request.user
        )
    except (ParcoursCertification.DoesNotExist, ValueError, TypeError):
        return None


def planning_queryset():
    tasks = TacheRevision.objects.select_related("module", "chapitre", "certification",
                                                 "seance__planning")
    return PlanningRevision.objects.select_related(
        "parcours_certification__certification"
    ).prefetch_related(
        Prefetch("seances", queryset=SeanceRevision.objects.prefetch_related(
            Prefetch("taches", queryset=tasks))),
    )


def planning_payload(request, parcours, plan):
    history = TacheRevision.objects.filter(
        seance__planning__parcours_certification=parcours, seance__planning__statut="archive",
        statut="terminee",
    ).select_related("module", "chapitre", "certification", "seance__planning")
    data = PlanningSerializer(plan).data if plan else None
    return {
        "parcours_id": parcours.id,
        "planning": data,
        "historique_terminees": TacheSerializer(history, many=True).data,
        "progression": progression_parcours(parcours),
        "versions": list(parcours.plannings.order_by("-version").values(
            "id", "version", "statut", "motif", "date_generation")),
    }


class DisponibilitesSerializer(serializers.Serializer):
    disponibilites = DisponibiliteInputSerializer(many=True)

    def validate_disponibilites(self, value):
        return validate_disponibilites(value)


class DisponibilitesView(APIView):
    """US10 — consulter / enregistrer / modifier les disponibilités d'une certification."""

    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = DisponibilitesSerializer

    def get(self, request, pk):
        parcours = own_parcours(request, pk)
        if parcours is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(self._payload(parcours))

    def put(self, request, pk):
        parcours = own_parcours(request, pk)
        if parcours is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        serializer = DisponibilitesSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        enregistrer_disponibilites(parcours, serializer.validated_data["disponibilites"])
        # Point 5 : modification des disponibilités → recalcul du calendrier restant
        if active_planning(parcours):
            try:
                replanifier(parcours, motif="disponibilites")
            except PlanningError:
                pass
        for key in ("duree_seance_minutes", "volume_horaire_estime"):
            if key in request.data:
                value = request.data.get(key)
                try:
                    value = int(value) if value not in (None, "") else None
                except (TypeError, ValueError):
                    return Response({key: "Valeur numérique attendue."}, status=400)
                if value is not None and not (15 <= value <= 300 if key == "duree_seance_minutes"
                                              else 1 <= value <= 1000):
                    return Response({key: "Valeur hors limites."}, status=400)
                setattr(parcours, key, value)
        parcours.save()
        return Response(self._payload(parcours))

    def _payload(self, parcours):
        return {
            "parcours_id": parcours.id,
            "disponibilites": [
                {"jour_semaine": d.jour_semaine, "jour_label": d.get_jour_semaine_display(),
                 "duree_disponible_minutes": d.duree_disponible_minutes}
                for d in parcours.disponibilites.all()
            ],
            "duree_seance_minutes": parcours.duree_seance_minutes,
            "volume_horaire_estime": parcours.volume_horaire_estime,
            "a_planning": active_planning(parcours) is not None,
        }


class PlanningView(APIView):
    """US11 — planning actif d'une certification commencée."""

    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = PlanningSerializer

    def get(self, request, pk):
        parcours = own_parcours(request, pk)
        if parcours is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        # Point 5 : recalcul à l'ouverture s'il y a des tâches en retard
        if needs_replan_on_open(parcours):
            try:
                plan = replanifier(parcours, motif="taches_en_retard")
            except PlanningError:
                plan = planning_queryset().filter(
                    parcours_certification=parcours, statut="actif"
                ).first()
        else:
            plan = planning_queryset().filter(
                parcours_certification=parcours, statut="actif"
            ).first()
        return Response(planning_payload(request, parcours, plan))


class GenererPlanningView(APIView):
    """US12 — générer (ou régénérer) / adapter le planning."""

    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = PlanningSerializer
    motif = "generation"

    def post(self, request, pk):
        parcours = own_parcours(request, pk)
        if parcours is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        confirmer = bool(request.data.get("confirmer"))
        date_debut = None
        if request.data.get("date_debut"):
            try:
                date_debut = serializers.DateField().to_internal_value(request.data["date_debut"])
            except serializers.ValidationError:
                return Response({"date_debut": "Date invalide."}, status=400)
            if date_debut < timezone.localdate():
                return Response({"date_debut": "La date ne peut pas être dans le passé."},
                                status=400)
        motif = self.motif
        if motif == "generation" and active_planning(parcours):
            motif = "regeneration"
        try:
            plan = generer_planning(parcours, motif=motif, date_debut=date_debut,
                                    confirmer=confirmer)
        except PlanningError as exc:
            return Response(exc.as_response(), status=exc.status_code)
        plan = planning_queryset().get(pk=plan.pk)
        return Response(planning_payload(request, parcours, plan), status=status.HTTP_201_CREATED)


class AdapterPlanningView(GenererPlanningView):
    motif = "adaptation"


class MesPlanningsView(APIView):
    """Résumé des plannings actifs de l'étudiant (sélecteur de certification)."""

    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = PlanningSerializer

    def get(self, request):
        items = []
        parcours_qs = ParcoursCertification.objects.filter(
            student=request.user, statut="en_cours"
        ).select_related("certification")
        for parcours in parcours_qs:
            plan = active_planning(parcours)
            items.append({
                "parcours_id": parcours.id,
                "certification": {"id": parcours.certification_id,
                                  "code": parcours.certification.code,
                                  "nom": parcours.certification.nom,
                                  "fournisseur": parcours.certification.fournisseur,
                                  "domaine": parcours.certification.domaine},
                "planning_id": plan.id if plan else None,
                "version": plan.version if plan else None,
                "date_fin_estimee": plan.date_fin_estimee if plan else None,
                "a_disponibilites": parcours.disponibilites.exists(),
                "progression": progression_parcours(parcours),
            })
        return Response(items)


class MesTachesView(APIView):
    """US13 — liste des tâches (filtres : date, du, au, statut, parcours)."""

    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = TacheSerializer

    def get(self, request):
        qs = TacheRevision.objects.filter(
            seance__planning__student=request.user, seance__planning__statut="actif"
        ).select_related("module", "chapitre", "certification", "seance__planning")
        params = request.query_params
        if params.get("parcours"):
            qs = qs.filter(seance__planning__parcours_certification_id=params["parcours"])
        if params.get("date"):
            qs = qs.filter(date_prevue=params["date"])
        if params.get("du"):
            qs = qs.filter(date_prevue__gte=params["du"])
        if params.get("au"):
            qs = qs.filter(date_prevue__lte=params["au"])
        statut = params.get("statut")
        if statut == "en_retard":
            qs = qs.exclude(statut="terminee").filter(date_prevue__lt=timezone.localdate())
        elif statut:
            qs = qs.filter(statut=statut)
        return Response(TacheSerializer(qs[:500], many=True).data)


class HistoriqueTachesView(APIView):
    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = TacheSerializer

    def get(self, request):
        qs = TacheRevision.objects.filter(
            seance__planning__student=request.user, statut="terminee"
        ).select_related("module", "chapitre", "certification", "seance__planning").order_by(
            "-date_realisation")
        return Response(TacheSerializer(qs[:500], many=True).data)


class TacheView(APIView):
    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = TacheStatutSerializer

    def _get(self, request, pk):
        try:
            return TacheRevision.objects.select_related(
                "seance__planning", "certification", "module", "chapitre"
            ).get(pk=pk, seance__planning__student=request.user)
        except (TacheRevision.DoesNotExist, ValueError, TypeError):
            return None

    def get(self, request, pk):
        task = self._get(request, pk)
        if task is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(TacheSerializer(task).data)

    def patch(self, request, pk):
        task = self._get(request, pk)
        if task is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if task.seance.planning.statut != "actif":
            return Response({"detail": "Cette tâche appartient à une ancienne version du planning "
                                       "et ne peut plus être modifiée."}, status=400)
        serializer = TacheStatutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        changer_statut_tache(task, serializer.validated_data["statut"])
        parcours = task.seance.planning.parcours_certification
        # Point 5 : après cochage d'une tâche, replanifier le reste
        if serializer.validated_data["statut"] == "terminee":
            try:
                replanifier(parcours, motif="progression")
            except PlanningError:
                pass
        return Response({"tache": TacheSerializer(task).data,
                         "progression": progression_parcours(parcours)})
