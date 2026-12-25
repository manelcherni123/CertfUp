from django.utils import timezone
from rest_framework import serializers

from catalog.serializers import CertificationListSerializer

from .models import ParcoursCertification


class ParcoursSerializer(serializers.ModelSerializer):
    certification = CertificationListSerializer(read_only=True)
    statut_label = serializers.CharField(source="get_statut_display", read_only=True)
    a_planning = serializers.SerializerMethodField()
    disponibilites = serializers.SerializerMethodField()
    progression = serializers.SerializerMethodField()

    class Meta:
        model = ParcoursCertification
        fields = [
            "id", "statut", "statut_label", "date_debut", "date_obtention",
            "volume_horaire_estime", "duree_seance_minutes", "date_objectif",
            "created_at", "updated_at", "certification", "a_planning", "disponibilites",
            "progression",
        ]

    def get_a_planning(self, obj):
        return obj.plannings.filter(statut="actif").exists()

    def get_disponibilites(self, obj):
        return [
            {"jour_semaine": d.jour_semaine, "jour_label": d.get_jour_semaine_display(),
             "duree_disponible_minutes": d.duree_disponible_minutes}
            for d in obj.disponibilites.all()
        ]

    def get_progression(self, obj):
        from revision_plans.services import progression_parcours

        return progression_parcours(obj)


class DisponibiliteInputSerializer(serializers.Serializer):
    jour_semaine = serializers.IntegerField(min_value=0, max_value=6)
    duree_disponible_minutes = serializers.IntegerField(min_value=15, max_value=600)

    def validate_duree_disponible_minutes(self, value):
        if value % 15:
            raise serializers.ValidationError("La durée doit être un multiple de 15 minutes.")
        return value


def validate_disponibilites(items):
    if not items:
        raise serializers.ValidationError("Sélectionnez au moins un jour de disponibilité.")
    days = [item["jour_semaine"] for item in items]
    if len(days) != len(set(days)):
        raise serializers.ValidationError("Chaque jour ne peut être sélectionné qu'une seule fois.")
    return items


class CommencerSerializer(serializers.Serializer):
    """Payload of the « Commencer cette certification » dialog (US09/US10/US12)."""

    certification_id = serializers.IntegerField()
    disponibilites = DisponibiliteInputSerializer(many=True)
    date_debut = serializers.DateField(required=False)
    duree_seance_minutes = serializers.IntegerField(
        min_value=15, max_value=300, required=False, allow_null=True
    )
    volume_horaire_estime = serializers.IntegerField(
        min_value=1, max_value=1000, required=False, allow_null=True
    )
    date_objectif = serializers.DateField(required=False, allow_null=True)
    generer_planning = serializers.BooleanField(default=True)

    def validate_disponibilites(self, value):
        return validate_disponibilites(value)

    def validate_date_debut(self, value):
        if value < timezone.localdate():
            raise serializers.ValidationError("La date de début ne peut pas être dans le passé.")
        return value

    def validate(self, attrs):
        debut = attrs.get("date_debut") or timezone.localdate()
        objectif = attrs.get("date_objectif")
        if objectif and objectif <= debut:
            raise serializers.ValidationError(
                {"date_objectif": "La date objectif doit être postérieure à la date de début."}
            )
        return attrs
