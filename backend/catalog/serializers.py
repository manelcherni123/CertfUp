from decimal import Decimal

from rest_framework import serializers

from .models import (
    Certification,
    Chapitre,
    ModuleFormation,
    RessourcePedagogique,
)


class StringListField(serializers.Field):
    """Stores a list of strings as one item per line."""

    default_error_messages = {
        "not_a_list": "Ce champ doit être fourni sous forme de liste.",
    }

    def get_attribute(self, instance):
        # DRF skips to_representation() for None: always expose a list.
        value = super().get_attribute(instance)
        return "" if value is None else value

    def to_representation(self, value):
        if not value:
            return []
        return [line.strip() for line in str(value).splitlines() if line.strip()]

    def to_internal_value(self, data):
        if data is None:
            return None
        if not isinstance(data, list):
            self.fail("not_a_list")
        items = []
        for item in data:
            if not isinstance(item, str):
                self.fail("not_a_list")
            item = item.strip()
            if item:
                items.append(item)
        return "\n".join(items) if items else None


# ---------------------------------------------------------------------------
# Programme de formation
# ---------------------------------------------------------------------------


class RessourceSerializer(serializers.ModelSerializer):
    type_label = serializers.CharField(source="get_type_ressource_display", read_only=True)

    class Meta:
        model = RessourcePedagogique
        fields = [
            "id", "certification", "module", "chapitre", "titre", "description",
            "type_ressource", "type_label", "url", "source", "ordre",
        ]

    def validate(self, attrs):
        certification = attrs.get("certification") or getattr(self.instance, "certification", None)
        module = attrs.get("module", getattr(self.instance, "module", None))
        chapitre = attrs.get("chapitre", getattr(self.instance, "chapitre", None))
        if module and certification and module.certification_id != certification.id:
            raise serializers.ValidationError(
                {"module": "Ce module n'appartient pas à cette certification."}
            )
        if chapitre and module and chapitre.module_id != module.id:
            raise serializers.ValidationError(
                {"chapitre": "Ce chapitre n'appartient pas à ce module."}
            )
        if chapitre and not module:
            attrs["module"] = chapitre.module
        return attrs


class ChapitreSerializer(serializers.ModelSerializer):
    competences = StringListField(required=False, allow_null=True)
    contenu_points = serializers.SerializerMethodField()
    ressources = serializers.SerializerMethodField()

    class Meta:
        model = Chapitre
        fields = [
            "id", "module", "titre", "description", "contenu", "contenu_points",
            "duree_estimee_minutes", "competences", "ordre", "ressources",
        ]
        extra_kwargs = {"ordre": {"required": False}}

    def get_contenu_points(self, obj):
        if not obj.contenu:
            return []
        return [line.strip() for line in obj.contenu.splitlines() if line.strip()]

    def get_ressources(self, obj):
        return RessourceSerializer(obj.ressources.all(), many=True).data

    def validate_duree_estimee_minutes(self, value):
        if value is not None and not 1 <= value <= 6000:
            raise serializers.ValidationError("La durée doit être comprise entre 1 et 6000 minutes.")
        return value

    def create(self, validated_data):
        if "ordre" not in validated_data:
            module = validated_data["module"]
            validated_data["ordre"] = module.chapitres.count() + 1
        return super().create(validated_data)


class ModuleSerializer(serializers.ModelSerializer):
    objectifs = StringListField(required=False, allow_null=True)
    chapitres = ChapitreSerializer(many=True, read_only=True)
    ressources = serializers.SerializerMethodField()
    duree_totale_minutes = serializers.SerializerMethodField()

    class Meta:
        model = ModuleFormation
        fields = [
            "id", "certification", "titre", "description", "objectifs",
            "duree_estimee_minutes", "duree_totale_minutes", "poids_examen", "poids_pourcent", "ordre",
            "source", "source_url", "niveau_confiance", "version_guide", "chapitres", "ressources",
        ]
        read_only_fields = ["source"]
        extra_kwargs = {"ordre": {"required": False}}

    def get_ressources(self, obj):
        items = [r for r in obj.ressources.all() if r.chapitre_id is None]
        return RessourceSerializer(items, many=True).data

    def get_duree_totale_minutes(self, obj):
        if obj.duree_estimee_minutes:
            return obj.duree_estimee_minutes
        durations = [c.duree_estimee_minutes for c in obj.chapitres.all()]
        if durations and all(durations):
            return sum(durations)
        return None

    def validate_duree_estimee_minutes(self, value):
        if value is not None and not 1 <= value <= 60000:
            raise serializers.ValidationError("La durée doit être comprise entre 1 et 60000 minutes.")
        return value

    def create(self, validated_data):
        if "ordre" not in validated_data:
            validated_data["ordre"] = validated_data["certification"].modules.count() + 1
        validated_data["source"] = "admin"
        return super().create(validated_data)


class ReorderSerializer(serializers.Serializer):
    ordre = serializers.ListField(child=serializers.IntegerField(), allow_empty=False)


# ---------------------------------------------------------------------------
# Certifications
# ---------------------------------------------------------------------------

LIST_FIELDS = [
    "id",
    "code",
    "code_examen",
    "nom",
    "fournisseur",
    "domaine",
    "domaine_label",
    "sous_domaine",
    "niveau",
    "niveau_label",
    "duree_preparation_heures",
    "duree_preparation_semaines",
    "duree_examen_minutes",
    "valeur_indicative",
    "devise",
    "incluse_frais_tekup",
    "incluse_bourse",
    "est_active",
    "statut_verification",
    "statut_verification_label",
    "statut_editeur",
    "image",
    "a_examen_blanc",
    "nb_examens_blancs",
    "nb_modules",
    "est_favori",
    "dans_mon_parcours",
    "statut_parcours",
    "updated_at",
]


class CertificationListSerializer(serializers.ModelSerializer):
    domaine_label = serializers.CharField(source="get_domaine_display", read_only=True)
    niveau_label = serializers.SerializerMethodField()
    statut_verification_label = serializers.CharField(
        source="get_statut_verification_display", read_only=True
    )
    a_examen_blanc = serializers.SerializerMethodField()
    nb_examens_blancs = serializers.SerializerMethodField()
    nb_modules = serializers.SerializerMethodField()
    est_favori = serializers.SerializerMethodField()
    dans_mon_parcours = serializers.SerializerMethodField()
    statut_parcours = serializers.SerializerMethodField()

    class Meta:
        model = Certification
        fields = LIST_FIELDS

    def get_niveau_label(self, obj):
        return obj.get_niveau_display() if obj.niveau else None

    def _student(self):
        request = self.context.get("request")
        if request and request.user.is_authenticated and request.user.role == "student":
            return request.user
        return None

    def get_nb_examens_blancs(self, obj):
        value = getattr(obj, "nb_examens_blancs", None)
        if value is not None:
            return value
        qs = obj.mock_exams.all()
        if self._student():
            qs = qs.filter(est_publie=True)
        return qs.count()

    def get_a_examen_blanc(self, obj):
        return self.get_nb_examens_blancs(obj) > 0

    def get_nb_modules(self, obj):
        value = getattr(obj, "nb_modules", None)
        return value if value is not None else obj.modules.count()

    def get_est_favori(self, obj):
        value = getattr(obj, "est_favori", None)
        if value is not None:
            return bool(value)
        student = self._student()
        return bool(student and obj.favoris.filter(student=student).exists())

    def get_statut_parcours(self, obj):
        if hasattr(obj, "statut_parcours"):
            return obj.statut_parcours
        student = self._student()
        if not student:
            return None
        item = obj.parcours.filter(student=student).first()
        return item.statut if item else None

    def get_dans_mon_parcours(self, obj):
        return self.get_statut_parcours(obj) in ("en_cours", "obtenue")


class CertificationDetailSerializer(CertificationListSerializer):
    objectifs = StringListField()
    competences = StringListField()
    prerequis = StringListField()
    debouches = StringListField()
    technologies = StringListField()
    programme = serializers.SerializerMethodField()
    ressources = serializers.SerializerMethodField()
    examens_blancs = serializers.SerializerMethodField()
    parcours_id = serializers.SerializerMethodField()

    class Meta(CertificationListSerializer.Meta):
        fields = LIST_FIELDS + [
            "libelle_tekup",
            "categorie_tekup",
            "niveau_officiel",
            "description",
            "objectifs",
            "public_cible",
            "competences",
            "prerequis",
            "debouches",
            "technologies",
            "format_examen",
            "nombre_questions",
            "note_reussite",
            "langue_examen",
            "modalites_examen",
            "prix_etudiant",
            "source_url",
            "guide_officiel_url",
            "provider_url",
            "source_catalogue",
            "sources_complementaires",
            "note_source",
            "date_consultation_source",
            "provenance",
            "programme",
            "ressources",
            "examens_blancs",
            "parcours_id",
            "created_at",
        ]

    def get_programme(self, obj):
        modules = obj.modules.prefetch_related("chapitres__ressources", "ressources")
        return ModuleSerializer(modules, many=True).data

    def get_ressources(self, obj):
        items = obj.ressources.filter(module__isnull=True, chapitre__isnull=True)
        return RessourceSerializer(items, many=True).data

    def get_examens_blancs(self, obj):
        exams = obj.mock_exams.all()
        if self._student():
            exams = exams.filter(est_publie=True)
        return [
            {
                "id": exam.id,
                "titre": exam.titre,
                "duree_minutes": exam.duree_minutes,
                "note_reussite": exam.note_reussite,
                "nb_questions": exam.questions.count(),
                "est_publie": exam.est_publie,
            }
            for exam in exams
        ]

    def get_parcours_id(self, obj):
        student = self._student()
        if not student:
            return None
        item = obj.parcours.filter(student=student).first()
        return item.id if item else None


# Fields the administrator may edit. Provenance is updated automatically.
WRITE_FIELDS = [
    "id",
    "code",
    "code_examen",
    "nom",
    "fournisseur",
    "domaine",
    "sous_domaine",
    "niveau",
    "description",
    "objectifs",
    "public_cible",
    "competences",
    "prerequis",
    "debouches",
    "technologies",
    "duree_preparation_heures",
    "duree_preparation_semaines",
    "duree_examen_minutes",
    "format_examen",
    "nombre_questions",
    "note_reussite",
    "langue_examen",
    "modalites_examen",
    "valeur_indicative",
    "prix_etudiant",
    "devise",
    "incluse_frais_tekup",
    "incluse_bourse",
    "image",
    "source_url",
    "guide_officiel_url",
    "provider_url",
    "statut_editeur",
    "est_active",
]

TRACKED_FIELDS = [f for f in WRITE_FIELDS if f not in ("id", "est_active")]


class CertificationWriteSerializer(serializers.ModelSerializer):
    objectifs = StringListField(required=False, allow_null=True)
    competences = StringListField(required=False, allow_null=True)
    prerequis = StringListField(required=False, allow_null=True)
    debouches = StringListField(required=False, allow_null=True)
    technologies = StringListField(required=False, allow_null=True)
    duree_preparation_heures = serializers.IntegerField(
        min_value=1, max_value=2000, required=False, allow_null=True
    )
    duree_preparation_semaines = serializers.IntegerField(
        min_value=1, max_value=104, required=False, allow_null=True
    )
    duree_examen_minutes = serializers.IntegerField(
        min_value=1, max_value=1440, required=False, allow_null=True
    )
    nombre_questions = serializers.IntegerField(
        min_value=1, max_value=1000, required=False, allow_null=True
    )
    valeur_indicative = serializers.DecimalField(
        max_digits=10, decimal_places=2, min_value=Decimal("0"), required=False, allow_null=True
    )
    prix_etudiant = serializers.DecimalField(
        max_digits=10, decimal_places=2, min_value=Decimal("0"), required=False, allow_null=True
    )

    class Meta:
        model = Certification
        fields = WRITE_FIELDS

    def validate_code(self, value):
        value = value.strip().upper()
        qs = Certification.objects.filter(code__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("Une certification avec ce code existe déjà.")
        return value

    def validate_guide_officiel_url(self, value):
        value = (value or "").strip()
        if not value:
            return None
        if not value.lower().startswith(("http://", "https://")):
            raise serializers.ValidationError("Le lien doit commencer par http:// ou https://.")
        return value

    def validate_devise(self, value):
        if value:
            value = value.strip().upper()
            if len(value) != 3:
                raise serializers.ValidationError("La devise doit être un code ISO à 3 lettres.")
        return value or None

    def validate(self, attrs):
        has_amount = any(
            attrs.get(key, getattr(self.instance, key, None)) is not None
            for key in ("valeur_indicative", "prix_etudiant")
        )
        devise = attrs.get("devise", getattr(self.instance, "devise", None))
        if has_amount and not devise:
            raise serializers.ValidationError(
                {"devise": "Indiquez la devise du montant renseigné."}
            )
        if self.instance is None and not (attrs.get("description") or "").strip():
            raise serializers.ValidationError({"description": "La description est obligatoire."})
        return attrs

    def _mark_provenance(self, instance, validated_data, before=None):
        provenance = dict(instance.provenance or {})
        for field in TRACKED_FIELDS:
            if field not in validated_data:
                continue
            new_value = validated_data[field]
            old_value = (before or {}).get(field)
            if before is None or new_value != old_value:
                if new_value in (None, ""):
                    provenance.pop(field, None)
                else:
                    provenance[field] = "admin"
        return provenance

    def create(self, validated_data):
        instance = Certification(**validated_data)
        instance.provenance = self._mark_provenance(instance, validated_data)
        instance.statut_verification = "admin"
        instance.save()
        return instance

    def update(self, instance, validated_data):
        before = {field: getattr(instance, field) for field in TRACKED_FIELDS}
        for key, value in validated_data.items():
            setattr(instance, key, value)
        instance.provenance = self._mark_provenance(instance, validated_data, before)
        if instance.statut_verification in ("partiel", "non_verifie"):
            instance.statut_verification = "admin"
        instance.save()
        return instance
