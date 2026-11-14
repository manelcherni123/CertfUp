from rest_framework import serializers

from catalog.serializers import CertificationListSerializer

from .models import STATUTS_DEMANDE, ExamRequest, JourneyItem


class JourneyItemSerializer(serializers.ModelSerializer):
    certification = CertificationListSerializer(read_only=True)
    statut_label = serializers.CharField(source="get_statut_display", read_only=True)

    class Meta:
        model = JourneyItem
        fields = ["id", "statut", "statut_label", "ajoutee_le", "certification"]


class ExamRequestSerializer(serializers.ModelSerializer):
    certification = CertificationListSerializer(read_only=True)
    statut_label = serializers.CharField(source="get_statut_display", read_only=True)

    class Meta:
        model = ExamRequest
        fields = [
            "id",
            "statut",
            "statut_label",
            "message",
            "motif_decision",
            "created_at",
            "updated_at",
            "decide_le",
            "certification",
        ]


class ExamRequestCreateSerializer(serializers.Serializer):
    certification_id = serializers.IntegerField()
    message = serializers.CharField(
        required=False, allow_blank=True, allow_null=True, max_length=2000
    )


class ExamRequestAdminSerializer(serializers.ModelSerializer):
    """Read/write serializer used by administrators to manage the lifecycle."""

    statut = serializers.ChoiceField(
        choices=[code for code, _label in STATUTS_DEMANDE]
    )
    student = serializers.SerializerMethodField()
    certification = serializers.SerializerMethodField()

    class Meta:
        model = ExamRequest
        fields = [
            "id",
            "student",
            "certification",
            "statut",
            "message",
            "motif_decision",
            "created_at",
            "updated_at",
            "decide_le",
        ]
        read_only_fields = ["created_at", "updated_at", "decide_le"]

    def get_student(self, obj):
        return {
            "id": obj.student_id,
            "email": obj.student.email,
            "first_name": obj.student.first_name,
            "last_name": obj.student.last_name,
        }

    def get_certification(self, obj):
        return {
            "id": obj.certification_id,
            "code": obj.certification.code,
            "nom": obj.certification.nom,
        }
