from rest_framework import serializers

from catalog.serializers import CertificationListSerializer

from .models import JourneyItem


class JourneyItemSerializer(serializers.ModelSerializer):
    certification = CertificationListSerializer(read_only=True)
    statut_label = serializers.CharField(source="get_statut_display", read_only=True)

    class Meta:
        model = JourneyItem
        fields = ["id", "statut", "statut_label", "ajoutee_le", "certification"]
