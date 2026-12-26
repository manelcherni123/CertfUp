from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminRole, IsStudentRole
from exams.models import TentativeExamen

from .models import STATUTS_DEMANDE, DemandeExamen
from .serializers import AdminDemandeSerializer, DemandeCreateSerializer, DemandeSerializer
from .services import DemandeError, changer_statut_demande, creer_demande, eligible_parcours


class MesDemandesView(APIView):
    """US15 — consulter mes demandes · US16 — créer une demande."""

    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = DemandeSerializer

    def get(self, request):
        qs = DemandeExamen.objects.filter(student=request.user).select_related(
            "certification").prefetch_related("historique")
        statut = request.query_params.get("statut")
        if statut:
            qs = qs.filter(statut=statut)
        return Response({
            "statuts": [{"value": v, "label": label} for v, label in STATUTS_DEMANDE],
            "results": DemandeSerializer(qs, many=True).data,
        })

    def post(self, request):
        payload = DemandeCreateSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        data = payload.validated_data
        try:
            demande = creer_demande(request.user, data["certification_id"],
                                    data.get("date_souhaitee"),
                                    data.get("informations_complementaires"))
        except DemandeError as exc:
            body = {"detail": exc.message}
            if exc.field:
                body[exc.field] = [exc.message]
            return Response(body, status=exc.status_code)
        return Response(DemandeSerializer(demande).data, status=status.HTTP_201_CREATED)


class DemandeDetailView(APIView):
    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = DemandeSerializer

    def get(self, request, pk):
        try:
            demande = DemandeExamen.objects.select_related("certification").get(
                pk=pk, student=request.user)
        except (DemandeExamen.DoesNotExist, ValueError, TypeError):
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(DemandeSerializer(demande).data)


@extend_schema(responses=OpenApiTypes.OBJECT)
class EligibiliteView(APIView):
    """Certifications pour lesquelles une demande peut être déposée."""

    permission_classes = [IsAuthenticated, IsStudentRole]

    def get(self, request):
        items = []
        for parcours in eligible_parcours(request.user):
            cert = parcours.certification
            best = (TentativeExamen.objects.filter(student=request.user,
                                                   examen__certification=cert)
                    .exclude(statut="en_cours").order_by("-pourcentage").first())
            items.append({
                "parcours_id": parcours.id,
                "certification": {
                    "id": cert.id, "code": cert.code, "code_examen": cert.code_examen,
                    "nom": cert.nom, "fournisseur": cert.fournisseur, "domaine": cert.domaine,
                    "duree_examen_minutes": cert.duree_examen_minutes,
                    "format_examen": cert.format_examen, "langue_examen": cert.langue_examen,
                    "modalites_examen": cert.modalites_examen,
                    "valeur_indicative": cert.valeur_indicative, "devise": cert.devise,
                    "incluse_frais_tekup": cert.incluse_frais_tekup,
                    "source_url": cert.source_url,
                },
                "meilleur_examen_blanc": (
                    {"pourcentage": best.pourcentage, "statut": best.statut} if best else None
                ),
            })
        return Response(items)


class AdminDemandesView(APIView):
    """US18 — consultation et traitement administratif des demandes."""

    permission_classes = [IsAuthenticated, IsAdminRole]

    def get(self, request):
        qs = DemandeExamen.objects.all().select_related(
            "student", "certification"
        ).prefetch_related("historique")
        statut = request.query_params.get("statut")
        if statut:
            qs = qs.filter(statut=statut)
        return Response({
            "statuts": [{"value": v, "label": label} for v, label in STATUTS_DEMANDE],
            "count": qs.count(),
            "results": AdminDemandeSerializer(qs, many=True).data,
        })


class AdminDemandeDetailView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]

    def patch(self, request, pk):
        try:
            demande = DemandeExamen.objects.get(pk=pk)
        except (DemandeExamen.DoesNotExist, ValueError, TypeError):
            return Response(status=status.HTTP_404_NOT_FOUND)
        statut = request.data.get("statut")
        if statut is None:
            statut = demande.statut
        commentaire = request.data.get("commentaire_administration")
        try:
            changer_statut_demande(demande, statut, commentaire)
        except DemandeError as exc:
            body = {"detail": exc.message}
            if exc.field:
                body[exc.field] = [exc.message]
            return Response(body, status=exc.status_code)
        return Response(AdminDemandeSerializer(demande).data)
