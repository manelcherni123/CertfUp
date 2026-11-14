from rest_framework import serializers

from catalog.serializers import CertificationListSerializer

from .models import Favori


class FavoriSerializer(serializers.ModelSerializer):
    certification = CertificationListSerializer(read_only=True)

    class Meta:
        model = Favori
        fields = ["id", "date_ajout", "certification"]


class FavoriCreateSerializer(serializers.Serializer):
    certification_id = serializers.IntegerField()
