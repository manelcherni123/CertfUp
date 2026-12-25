from rest_framework import serializers

from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    type_label = serializers.CharField(source="get_type_display", read_only=True)
    demande_reference = serializers.CharField(source="demande.reference", read_only=True, default=None)
    demande_id = serializers.IntegerField(read_only=True)
    demande_statut = serializers.CharField(source="demande.get_statut_display", read_only=True, default=None)
    student_name = serializers.SerializerMethodField()
    certification_nom = serializers.CharField(source="demande.certification.nom", read_only=True, default=None)

    class Meta:
        model = Notification
        fields = [
            "id", "audience", "type", "type_label", "titre", "message", "demande", "demande_id",
            "demande_reference", "demande_statut", "student_name", "certification_nom",
            "action_url", "date_creation", "lue", "date_lecture",
        ]
        read_only_fields = fields

    def get_student_name(self, obj):
        if obj.demande_id and obj.demande and obj.demande.student:
            return obj.demande.student.full_name
        return None
