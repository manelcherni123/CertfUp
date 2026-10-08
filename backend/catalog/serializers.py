from decimal import Decimal

from rest_framework import serializers

from accounts.constants import DOMAINES, NIVEAUX

from .models import Certification


class StringListField(serializers.Field):
    """Stores a list of strings as one item per line (Oracle-friendly)."""

    default_error_messages = {
        "not_a_list": "Ce champ doit être fourni sous forme de liste.",
    }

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


class CertificationListSerializer(serializers.ModelSerializer):
    domaine_label = serializers.CharField(source="get_domaine_display", read_only=True)
    niveau_label = serializers.CharField(source="get_niveau_display", read_only=True)
    a_examen_blanc = serializers.SerializerMethodField()
    dans_mon_parcours = serializers.SerializerMethodField()

    class Meta:
        model = Certification
        fields = [
            "id",
            "code",
            "nom",
            "fournisseur",
            "domaine",
            "domaine_label",
            "niveau",
            "niveau_label",
            "duree_preparation_heures",
            "prix",
            "devise",
            "incluse_bourse",
            "est_active",
            "a_examen_blanc",
            "dans_mon_parcours",
        ]

    def get_a_examen_blanc(self, obj):
        value = getattr(obj, "a_examen_blanc", None)
        if value is not None:
            return bool(value)
        return hasattr(obj, "mock_exam")

    def get_dans_mon_parcours(self, obj):
        value = getattr(obj, "dans_mon_parcours", None)
        if value is not None:
            return bool(value)
        request = self.context.get("request")
        if (
            request
            and request.user.is_authenticated
            and request.user.role == "student"
        ):
            from journey.models import JourneyItem

            return JourneyItem.objects.filter(
                student=request.user, certification=obj
            ).exists()
        return False


class CertificationDetailSerializer(CertificationListSerializer):
    competences = StringListField()
    prerequis = StringListField()
    debouches = StringListField()

    class Meta(CertificationListSerializer.Meta):
        fields = CertificationListSerializer.Meta.fields + [
            "description",
            "competences",
            "prerequis",
            "debouches",
            "duree_examen_minutes",
        ]


class CertificationWriteSerializer(serializers.ModelSerializer):
    competences = StringListField()
    prerequis = StringListField(required=False)
    debouches = StringListField(required=False)
    duree_preparation_heures = serializers.IntegerField(min_value=1, max_value=1000)
    duree_examen_minutes = serializers.IntegerField(
        min_value=1, required=False, allow_null=True
    )
    prix = serializers.DecimalField(
        max_digits=10, decimal_places=2, min_value=Decimal("0")
    )

    class Meta:
        model = Certification
        fields = [
            "id",
            "code",
            "nom",
            "fournisseur",
            "domaine",
            "niveau",
            "description",
            "competences",
            "prerequis",
            "debouches",
            "duree_preparation_heures",
            "duree_examen_minutes",
            "prix",
            "devise",
            "incluse_bourse",
            "est_active",
        ]

    def validate_code(self, value):
        qs = Certification.objects.filter(code__iexact=value.strip())
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                "Une certification avec ce code existe déjà."
            )
        return value.strip()

    def validate_description(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("La description est obligatoire.")
        return value

    def validate_competences(self, value):
        if not value:
            raise serializers.ValidationError(
                "Au moins une compétence est requise."
            )
        return value
