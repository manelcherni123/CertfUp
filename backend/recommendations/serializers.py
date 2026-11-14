from rest_framework import serializers

from catalog.serializers import CertificationListSerializer

from .models import Recommandation


class RecommandationSerializer(serializers.ModelSerializer):
    certification = CertificationListSerializer(read_only=True)
    score_pourcentage = serializers.SerializerMethodField()

    class Meta:
        model = Recommandation
        fields = ["id", "rang", "score", "score_pourcentage", "explication", "details",
                  "date_generation", "version_modele", "certification"]

    def get_score_pourcentage(self, obj):
        return round(obj.score * 100)
