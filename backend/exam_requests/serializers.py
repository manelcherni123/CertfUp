from rest_framework import serializers

from .models import DemandeExamen, HistoriqueStatutDemande


class HistoriqueSerializer(serializers.ModelSerializer):
    nouveau_statut_label = serializers.CharField(source="get_nouveau_statut_display", read_only=True)

    class Meta:
        model = HistoriqueStatutDemande
        fields = ["id", "ancien_statut", "nouveau_statut", "nouveau_statut_label", "date",
                  "commentaire"]


class DemandeSerializer(serializers.ModelSerializer):
    statut_label = serializers.CharField(source="get_statut_display", read_only=True)
    certification = serializers.SerializerMethodField()
    historique = HistoriqueSerializer(many=True, read_only=True)

    class Meta:
        model = DemandeExamen
        fields = ["id", "reference", "certification", "code_certification", "date_demande",
                  "date_souhaitee", "statut", "statut_label", "informations_complementaires",
                  "commentaire_administration", "date_mise_a_jour", "historique"]

    def get_certification(self, obj):
        cert = obj.certification
        return {"id": cert.id, "code": cert.code, "code_examen": cert.code_examen,
                "nom": cert.nom, "fournisseur": cert.fournisseur, "domaine": cert.domaine,
                "source_url": cert.source_url}


class DemandeCreateSerializer(serializers.Serializer):
    certification_id = serializers.IntegerField()
    date_souhaitee = serializers.DateField(required=False, allow_null=True)
    informations_complementaires = serializers.CharField(
        required=False, allow_blank=True, allow_null=True, max_length=2000
    )
