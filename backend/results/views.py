import os

from django.http import FileResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminRole, IsStudentRole

from .models import ISSUES, STATUTS_VALIDATION, ResultatDeclare
from .serializers import (
    AdminResultatSerializer,
    ResultatCreateSerializer,
    ResultatDecisionSerializer,
    ResultatSerializer,
)
from .services import ResultatError, declarer_resultat, eligibilite, valider_resultat


class MesResultatsView(APIView):
    """US21 : consulter mes résultats déclarés et déclarer un résultat."""

    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = ResultatSerializer

    def get(self, request):
        qs = ResultatDeclare.objects.filter(student=request.user).select_related(
            "certification", "demande"
        )
        statut = request.query_params.get("statut")
        if statut:
            qs = qs.filter(statut=statut)
        return Response({
            "statuts": [{"value": v, "label": label} for v, label in STATUTS_VALIDATION],
            "issues": [{"value": v, "label": label} for v, label in ISSUES],
            "results": ResultatSerializer(qs, many=True).data,
        })

    def post(self, request):
        payload = ResultatCreateSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        try:
            resultat = declarer_resultat(request.user, payload.validated_data)
        except ResultatError as exc:
            body = {"detail": exc.message}
            if exc.field:
                body[exc.field] = [exc.message]
            return Response(body, status=exc.status_code)
        return Response(ResultatSerializer(resultat).data, status=status.HTTP_201_CREATED)


def _servir_justificatif(resultat, download=False):
    if not resultat.justificatif:
        return Response({"detail": "Aucun justificatif associé à ce résultat."},
                        status=status.HTTP_404_NOT_FOUND)
    try:
        fichier = resultat.justificatif.open("rb")
    except (OSError, ValueError):
        return Response({"detail": "Le justificatif est introuvable sur le serveur."},
                        status=status.HTTP_404_NOT_FOUND)
    nom = os.path.basename(resultat.justificatif.name)
    return FileResponse(fichier, as_attachment=download, filename=nom)


class ResultatJustificatifView(APIView):
    """Justificatif d'un résultat, accessible uniquement à l'étudiant concerné."""

    permission_classes = [IsAuthenticated, IsStudentRole]

    def get(self, request, pk):
        try:
            resultat = ResultatDeclare.objects.get(pk=pk, student=request.user)
        except (ResultatDeclare.DoesNotExist, ValueError, TypeError):
            return Response(status=status.HTTP_404_NOT_FOUND)
        return _servir_justificatif(resultat, download=request.query_params.get("download") == "1")


class ResultatDetailView(APIView):
    permission_classes = [IsAuthenticated, IsStudentRole]
    serializer_class = ResultatSerializer

    def get(self, request, pk):
        try:
            resultat = ResultatDeclare.objects.select_related("certification", "demande").get(
                pk=pk, student=request.user
            )
        except (ResultatDeclare.DoesNotExist, ValueError, TypeError):
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(ResultatSerializer(resultat).data)


@extend_schema(responses=OpenApiTypes.OBJECT)
class EligibiliteResultatView(APIView):
    """Certifications pour lesquelles l'étudiant peut déclarer un résultat."""

    permission_classes = [IsAuthenticated, IsStudentRole]

    def get(self, request):
        return Response(eligibilite(request.user))


class AdminResultatsView(APIView):
    """US22 : consulter les résultats déclarés par les étudiants."""

    permission_classes = [IsAuthenticated, IsAdminRole]
    serializer_class = AdminResultatSerializer

    def get(self, request):
        qs = ResultatDeclare.objects.all().select_related(
            "student", "certification", "demande", "valide_par"
        )
        statut = request.query_params.get("statut")
        if statut:
            qs = qs.filter(statut=statut)
        issue = request.query_params.get("issue")
        if issue:
            qs = qs.filter(issue=issue)
        q = request.query_params.get("q")
        if q:
            from django.db.models import Q

            qs = qs.filter(
                Q(student__email__icontains=q) | Q(student__first_name__icontains=q)
                | Q(student__last_name__icontains=q) | Q(certification__nom__icontains=q)
                | Q(certification__code__icontains=q) | Q(reference__icontains=q)
            )
        return Response({
            "statuts": [{"value": v, "label": label} for v, label in STATUTS_VALIDATION],
            "issues": [{"value": v, "label": label} for v, label in ISSUES],
            "count": qs.count(),
            "results": AdminResultatSerializer(qs, many=True, context={"admin": True}).data,
        })


class AdminResultatJustificatifView(APIView):
    """Consultation du justificatif par l'administration (US22)."""

    permission_classes = [IsAuthenticated, IsAdminRole]

    def get(self, request, pk):
        try:
            resultat = ResultatDeclare.objects.select_related("student").get(pk=pk)
        except (ResultatDeclare.DoesNotExist, ValueError, TypeError):
            return Response(status=status.HTTP_404_NOT_FOUND)
        return _servir_justificatif(resultat, download=request.query_params.get("download") == "1")


class AdminResultatValidationView(APIView):
    """US23 : valider ou refuser un résultat déclaré."""

    permission_classes = [IsAuthenticated, IsAdminRole]
    serializer_class = ResultatDecisionSerializer

    def patch(self, request, pk):
        try:
            resultat = ResultatDeclare.objects.select_related(
                "student", "certification", "parcours", "demande"
            ).get(pk=pk)
        except (ResultatDeclare.DoesNotExist, ValueError, TypeError):
            return Response(status=status.HTTP_404_NOT_FOUND)
        payload = ResultatDecisionSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        try:
            valider_resultat(resultat, request.user, payload.validated_data["statut"],
                             payload.validated_data.get("commentaire_administration"))
        except ResultatError as exc:
            body = {"detail": exc.message}
            if exc.field:
                body[exc.field] = [exc.message]
            return Response(body, status=exc.status_code)
        return Response(AdminResultatSerializer(resultat, context={"admin": True}).data)
