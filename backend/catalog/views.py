from django.db.models import Exists, OuterRef
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.constants import DOMAINES, NIVEAUX
from accounts.permissions import IsAdminRole
from exams.models import MockExam
from journey.models import JourneyItem

from .filters import CertificationFilter
from .models import Certification
from .serializers import (
    CertificationDetailSerializer,
    CertificationListSerializer,
    CertificationWriteSerializer,
)


class CertificationViewSet(viewsets.ModelViewSet):
    queryset = Certification.objects.all()
    serializer_class = CertificationListSerializer
    filterset_class = CertificationFilter
    search_fields = ["nom", "code", "fournisseur"]
    ordering_fields = ["nom", "prix", "duree_preparation_heures"]
    ordering = ["nom", "id"]
    # DELETE is intentionally not allowed (deactivation only).
    http_method_names = ["get", "post", "put", "patch", "head", "options"]

    def get_permissions(self):
        if self.action in (
            "create",
            "update",
            "partial_update",
            "activer",
            "desactiver",
        ):
            return [IsAuthenticated(), IsAdminRole()]
        return [IsAuthenticated()]

    def get_serializer_class(self):
        if self.action in ("create", "update", "partial_update"):
            return CertificationWriteSerializer
        if self.action in ("retrieve", "activer", "desactiver"):
            return CertificationDetailSerializer
        return CertificationListSerializer

    def get_queryset(self):
        user = self.request.user
        qs = Certification.objects.all()
        qs = qs.annotate(
            a_examen_blanc=Exists(
                MockExam.objects.filter(certification=OuterRef("pk"))
            )
        )

        if user.is_authenticated and user.role == "student":
            # Students always see only active certifications.
            qs = qs.filter(est_active=True)
            qs = qs.annotate(
                dans_mon_parcours=Exists(
                    JourneyItem.objects.filter(
                        student=user, certification=OuterRef("pk")
                    )
                )
            )
        else:
            statut = self.request.query_params.get("statut", "tous")
            if statut == "actif":
                qs = qs.filter(est_active=True)
            elif statut == "inactif":
                qs = qs.filter(est_active=False)
        return qs

    def _detail_response(self, instance):
        serializer = CertificationDetailSerializer(
            instance, context=self.get_serializer_context()
        )
        return Response(serializer.data)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        instance = serializer.save()
        return Response(
            CertificationDetailSerializer(
                instance, context=self.get_serializer_context()
            ).data,
            status=status.HTTP_201_CREATED,
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(
            instance, data=request.data, partial=partial
        )
        serializer.is_valid(raise_exception=True)
        instance = serializer.save()
        return self._detail_response(instance)

    @action(detail=True, methods=["post"])
    def desactiver(self, request, pk=None):
        certification = self.get_object()
        certification.est_active = False
        certification.save(update_fields=["est_active", "updated_at"])
        return self._detail_response(certification)

    @action(detail=True, methods=["post"])
    def activer(self, request, pk=None):
        certification = self.get_object()
        certification.est_active = True
        certification.save(update_fields=["est_active", "updated_at"])
        return self._detail_response(certification)

    @action(
        detail=False,
        methods=["get"],
        url_path="options",
        permission_classes=[IsAuthenticated],
    )
    def list_options(self, request):
        fournisseurs = (
            Certification.objects.values_list("fournisseur", flat=True)
            .distinct()
            .order_by("fournisseur")
        )
        return Response(
            {
                "domaines": [
                    {"value": value, "label": label} for value, label in DOMAINES
                ],
                "niveaux": [
                    {"value": value, "label": label} for value, label in NIVEAUX
                ],
                "fournisseurs": list(fournisseurs),
            }
        )
