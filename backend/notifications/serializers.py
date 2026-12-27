from rest_framework import serializers

from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    type_label = serializers.CharField(source="get_type_display", read_only=True)
    demande_reference = serializers.CharField(source="demande.reference", read_only=True, default=None)
    demande_id = serializers.IntegerField(read_only=True)
    demande_statut = serializers.CharField(source="demande.get_statut_display", read_only=True, default=None)
    resultat_id = serializers.IntegerField(read_only=True, default=None)
    resultat_reference = serializers.CharField(source="resultat.reference", read_only=True, default=None)
    resultat_statut = serializers.CharField(source="resultat.get_statut_display", read_only=True, default=None)
    student_name = serializers.SerializerMethodField()
    certification_nom = serializers.SerializerMethodField()

    class Meta:
        model = Notification
        fields = [
            "id", "audience", "type", "type_label", "titre", "message", "demande", "demande_id",
            "demande_reference", "demande_statut", "resultat", "resultat_id",
            "resultat_reference", "resultat_statut", "student_name", "certification_nom",
            "action_url", "date_creation", "lue", "date_lecture",
        ]
        read_only_fields = fields

    def get_student_name(self, obj):
        source = obj.demande or obj.resultat
        if source and source.student:
            return source.student.full_name or source.student.email
        return None

    def get_certification_nom(self, obj):
        source = obj.demande or obj.resultat
        return source.certification.nom if source and source.certification else None
