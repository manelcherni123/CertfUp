from rest_framework import serializers

from .models import RevisionTask


class RevisionTaskSerializer(serializers.ModelSerializer):
    certification = serializers.SerializerMethodField()

    class Meta:
        model = RevisionTask
        fields = [
            "id",
            "titre",
            "description",
            "date_prevue",
            "duree_estimee_minutes",
            "est_terminee",
            "terminee_le",
            "position",
            "certification",
        ]

    def get_certification(self, obj):
        if obj.certification_id is None:
            return None
        return {
            "id": obj.certification_id,
            "code": obj.certification.code,
            "nom": obj.certification.nom,
        }
