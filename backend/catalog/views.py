from django.db import transaction
from django.db.models import Count
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.constants import DOMAINES, NIVEAUX
from accounts.permissions import IsAdminRole

from .filters import CertificationFilter
from .models import (
    STATUTS_VERIFICATION,
    TYPES_RESSOURCE,
    Certification,
    Chapitre,
    ModuleFormation,
    RessourcePedagogique,
)
from .serializers import (
    CertificationDetailSerializer,
    CertificationListSerializer,
    CertificationWriteSerializer,
    ChapitreSerializer,
    ModuleSerializer,
    ReorderSerializer,
    RessourceSerializer,
)
from .services import annotate_for_user, fix_null_counts, search_q


class CertificationViewSet(viewsets.ModelViewSet):
    """Catalogue (US04) et administration du catalogue (US05)."""

    queryset = Certification.objects.all()
    serializer_class = CertificationListSerializer
    filterset_class = CertificationFilter
    ordering_fields = ["nom", "valeur_indicative", "duree_preparation_heures", "fournisseur",
                       "updated_at", "code"]
    ordering = ["nom", "id"]
    # DELETE is intentionally not allowed (deactivation only).
    http_method_names = ["get", "post", "put", "patch", "head", "options"]

    def get_permissions(self):
        if self.action in ("create", "update", "partial_update", "activer", "desactiver",
                           "extraire_programme"):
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
        qs = annotate_for_user(Certification.objects.all(), user)
        if user.is_authenticated and user.role == "student":
            # Students always see only active certifications.
            qs = qs.filter(est_active=True)
        else:
            statut = self.request.query_params.get("statut", "tous")
            if statut == "actif":
                qs = qs.filter(est_active=True)
            elif statut == "inactif":
                qs = qs.filter(est_active=False)
        term = (self.request.query_params.get("search") or "").strip()
        if term:
            qs = qs.filter(search_q(term))
        return qs

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        return response

    def _detail_response(self, instance, status_code=status.HTTP_200_OK):
        instance = self.get_queryset().model.objects.filter(pk=instance.pk)
        instance = annotate_for_user(instance, self.request.user).get()
        fix_null_counts(instance)
        serializer = CertificationDetailSerializer(instance, context=self.get_serializer_context())
        return Response(serializer.data, status=status_code)

    def retrieve(self, request, *args, **kwargs):
        instance = fix_null_counts(self.get_object())
        serializer = CertificationDetailSerializer(instance, context=self.get_serializer_context())
        return Response(serializer.data)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        instance = serializer.save()
        return self._detail_response(instance, status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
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

    @action(detail=True, methods=["get"])
    def programme(self, request, pk=None):
        certification = self.get_object()
        modules = certification.modules.prefetch_related("chapitres__ressources", "ressources")
        return Response(ModuleSerializer(modules, many=True).data)

    @action(detail=True, methods=["post"], url_path="extraire-programme")
    def extraire_programme(self, request, pk=None):
        """Admin : extrait modules + poids depuis le guide officiel dont il a fourni le lien."""
        from .plan_extractor import candidate_urls, ensure_plan_for_certification
        import logging
        log = logging.getLogger(__name__)

        certification = self.get_object()
        if not candidate_urls(certification):
            return Response(
                {"detail": "Renseignez d'abord le lien du guide officiel dans la fiche.",
                 "code": "lien_absent"}, status=status.HTTP_400_BAD_REQUEST)
        remplacer = bool(request.data.get("remplacer"))
        try:
            report = ensure_plan_for_certification(
                certification, force=True, allow_fallback=False, remplacer=remplacer)
        except Exception as exc:
            log.exception("extraire_programme cert=%s", getattr(certification, "pk", None))
            return Response(
                {"detail": f"Erreur interne pendant l'extraction : {exc}",
                 "code": "erreur_interne", "errors": [str(exc)]},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        if report["status"] == "programme_existant":
            return Response(
                {"detail": "Un programme saisi ou importé existe déjà. Confirmez son remplacement.",
                 "code": "programme_existant", "nb_modules": report["nb_modules"]},
                status=status.HTTP_409_CONFLICT)
        if report["status"] == "echec":
            return Response(
                {"detail": "Extraction impossible depuis ce lien. Aucun changement n'a été fait.",
                 "code": "extraction_impossible", "errors": report["errors"]},
                status=status.HTTP_422_UNPROCESSABLE_ENTITY)
        modules = certification.modules.prefetch_related("chapitres__ressources", "ressources")
        return Response({**report, "programme": ModuleSerializer(modules, many=True).data})

    @action(detail=False, methods=["get"], url_path="options",
            permission_classes=[IsAuthenticated])
    def list_options(self, request):
        base = Certification.objects.all()
        if request.user.role == "student":
            base = base.filter(est_active=True)
        fournisseurs = list(
            base.values_list("fournisseur", flat=True).distinct().order_by("fournisseur")
        )
        domain_counts = dict(base.values_list("domaine").annotate(n=Count("id")))
        sous = {}
        for domaine, sous_domaine in (
            base.exclude(sous_domaine__isnull=True)
            .values_list("domaine", "sous_domaine").distinct().order_by("sous_domaine")
        ):
            sous.setdefault(domaine, []).append(sous_domaine)
        return Response(
            {
                "domaines": [
                    {"value": value, "label": label, "count": domain_counts.get(value, 0)}
                    for value, label in DOMAINES
                ],
                "sous_domaines": sous,
                "niveaux": [{"value": value, "label": label} for value, label in NIVEAUX],
                "fournisseurs": fournisseurs,
                "statuts_verification": [
                    {"value": value, "label": label} for value, label in STATUTS_VERIFICATION
                ],
                "types_ressource": [
                    {"value": value, "label": label} for value, label in TYPES_RESSOURCE
                ],
            }
        )


class _AdminOrderedViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsAdminRole]
    parent_field = None

    def _reorder(self, request, queryset):
        serializer = ReorderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ids = serializer.validated_data["ordre"]
        items = {obj.id: obj for obj in queryset}
        if set(ids) != set(items):
            raise ValidationError(
                {"ordre": "La liste doit contenir exactement tous les éléments à réordonner."}
            )
        with transaction.atomic():
            for index, item_id in enumerate(ids, start=1):
                obj = items[item_id]
                if obj.ordre != index:
                    obj.ordre = index
                    obj.save(update_fields=["ordre"])
        return Response(self.get_serializer(sorted(items.values(), key=lambda o: o.ordre),
                                            many=True).data)


class ModuleViewSet(_AdminOrderedViewSet):
    """Gestion des modules d'un programme de formation (US05)."""

    serializer_class = ModuleSerializer

    def get_queryset(self):
        qs = ModuleFormation.objects.select_related("certification").prefetch_related(
            "chapitres__ressources", "ressources"
        )
        certification = self.request.query_params.get("certification")
        if certification:
            qs = qs.filter(certification_id=certification)
        return qs

    @action(detail=False, methods=["post"])
    def reordonner(self, request):
        certification = request.data.get("certification")
        if not certification:
            raise ValidationError({"certification": "Ce champ est requis."})
        return self._reorder(request, ModuleFormation.objects.filter(certification_id=certification))


class ChapitreViewSet(_AdminOrderedViewSet):
    serializer_class = ChapitreSerializer

    def get_queryset(self):
        qs = Chapitre.objects.select_related("module").prefetch_related("ressources")
        module = self.request.query_params.get("module")
        if module:
            qs = qs.filter(module_id=module)
        return qs

    @action(detail=False, methods=["post"])
    def reordonner(self, request):
        module = request.data.get("module")
        if not module:
            raise ValidationError({"module": "Ce champ est requis."})
        return self._reorder(request, Chapitre.objects.filter(module_id=module))


class RessourceViewSet(_AdminOrderedViewSet):
    serializer_class = RessourceSerializer

    def get_queryset(self):
        qs = RessourcePedagogique.objects.all()
        for key in ("certification", "module", "chapitre"):
            value = self.request.query_params.get(key)
            if value:
                qs = qs.filter(**{f"{key}_id": value})
        return qs
