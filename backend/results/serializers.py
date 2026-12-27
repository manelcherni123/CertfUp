import os

from rest_framework import serializers

from .models import ISSUES, STATUTS_VALIDATION, ResultatDeclare

EXTENSIONS_AUTORISEES = (".pdf", ".png", ".jpg", ".jpeg", ".webp")
TAILLE_MAX = 10 * 1024 * 1024


class ResultatSerializer(serializers.ModelSerializer):
    statut_label = serializers.CharField(source="get_statut_display", read_only=True)
    issue_label = serializers.CharField(source="get_issue_display", read_only=True)
    certification = serializers.SerializerMethodField()
    demande_reference = serializers.CharField(source="demande.reference", read_only=True, default=None)
    valide_par_email = serializers.CharField(source="valide_par.email", read_only=True, default=None)
    justificatif_nom = serializers.SerializerMethodField()
    justificatif_taille = serializers.SerializerMethodField()
    justificatif_url = serializers.SerializerMethodField()

    class Meta:
        model = ResultatDeclare
        fields = [
            "id", "reference", "certification", "demande", "demande_reference", "parcours",
            "issue", "issue_label", "score", "date_examen", "reference_attestation",
            "justificatif_nom", "justificatif_taille", "justificatif_url",
            "commentaire_etudiant", "statut", "statut_label", "commentaire_administration",
            "date_declaration", "date_validation", "valide_par", "valide_par_email",
        ]
        read_only_fields = fields

    def get_certification(self, obj):
        cert = obj.certification
        return {
            "id": cert.id, "code": cert.code, "code_examen": cert.code_examen,
            "nom": cert.nom, "fournisseur": cert.fournisseur, "domaine": cert.domaine,
            "note_reussite": cert.note_reussite, "source_url": cert.source_url,
        }

    def get_justificatif_nom(self, obj):
        if not obj.justificatif:
            return None
        return os.path.basename(obj.justificatif.name)

    def get_justificatif_taille(self, obj):
        if not obj.justificatif:
            return None
        try:
            return obj.justificatif.size
        except (OSError, ValueError):
            return None

    def get_justificatif_url(self, obj):
        if not obj.justificatif:
            return None
        prefix = "/api/v1/admin/resultats" if self.context.get("admin") else "/api/v1/me/resultats"
        return f"{prefix}/{obj.pk}/justificatif/"


class AdminResultatSerializer(ResultatSerializer):
    student_email = serializers.CharField(source="student.email", read_only=True)
    student_name = serializers.SerializerMethodField()

    class Meta(ResultatSerializer.Meta):
        fields = ResultatSerializer.Meta.fields + ["student_email", "student_name"]

    def get_student_name(self, obj):
        name = obj.student.full_name
        return name or obj.student.email


class ResultatCreateSerializer(serializers.Serializer):
    certification_id = serializers.IntegerField()
    issue = serializers.ChoiceField(choices=ISSUES)
    score = serializers.DecimalField(max_digits=5, decimal_places=2, required=False,
                                     allow_null=True, max_value=100, min_value=0)
    date_examen = serializers.DateField()
    reference_attestation = serializers.CharField(
        required=False, allow_blank=True, allow_null=True, max_length=120
    )
    justificatif = serializers.FileField(required=True)
    commentaire_etudiant = serializers.CharField(
        required=False, allow_blank=True, allow_null=True, max_length=2000
    )

    def validate_justificatif(self, fichier):
        ext = os.path.splitext(fichier.name or "")[1].lower()
        if ext not in EXTENSIONS_AUTORISEES:
            raise serializers.ValidationError(
                "Format non accepté : téléversez un PDF ou une image (PNG, JPG, WEBP)."
            )
        if fichier.size > TAILLE_MAX:
            raise serializers.ValidationError("Le justificatif ne doit pas dépasser 10 Mo.")
        if fichier.size == 0:
            raise serializers.ValidationError("Le fichier est vide.")
        return fichier


class ResultatDecisionSerializer(serializers.Serializer):
    statut = serializers.ChoiceField(choices=[("valide", "Validé"), ("refuse", "Refusé")])
    commentaire_administration = serializers.CharField(
        required=False, allow_blank=True, allow_null=True, max_length=2000
    )
