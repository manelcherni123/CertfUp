from rest_framework import serializers

from .models import LONGUEUR_MAX_MESSAGE, Message

VIDE = "Le message ne peut pas être vide."


class MessageSerializer(serializers.ModelSerializer):
    """Seuls ``contenu`` et ``reponse_a`` sont acceptés : l'auteur vient du JWT."""

    contenu = serializers.CharField(
        max_length=LONGUEUR_MAX_MESSAGE,
        error_messages={
            "blank": VIDE,
            "required": VIDE,
            "null": VIDE,
            "max_length": "Le message ne doit pas dépasser {max_length} caractères.",
        },
    )
    reponse_a = serializers.IntegerField(write_only=True, required=False, allow_null=True)
    citation = serializers.SerializerMethodField()
    auteur = serializers.SerializerMethodField()
    est_moi = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = ["id", "certification", "contenu", "reponse_a", "citation",
                  "auteur", "est_moi", "date_publication"]
        read_only_fields = ["id", "certification", "date_publication"]

    def validate_contenu(self, value):
        # Refuse aussi un message composé uniquement de caractères invisibles.
        if not any(c.isprintable() and not c.isspace() for c in value):
            raise serializers.ValidationError(VIDE)
        return value

    def validate_reponse_a(self, value):
        """Le message cité doit appartenir à la même discussion."""
        if value is None:
            return None
        certification = self.context["certification"]
        message = certification.messages.filter(pk=value).first() if 0 < value < 2**63 else None
        if message is None:
            raise serializers.ValidationError("Le message auquel vous répondez est introuvable.")
        return message

    def get_citation(self, obj) -> dict | None:
        cite = obj.reponse_a
        if cite is None:
            return None
        return {
            "id": cite.id,
            "nom": cite.auteur.full_name or "Utilisateur",
            "extrait": cite.contenu[:140],
        }

    def get_auteur(self, obj) -> dict:
        # L'adresse e-mail n'est volontairement pas exposée aux autres utilisateurs.
        return {
            "id": obj.auteur_id,
            "nom": obj.auteur.full_name or "Utilisateur",
            "role": obj.auteur.role,
            "role_label": obj.auteur.get_role_display(),
        }

    def get_est_moi(self, obj) -> bool:
        return obj.auteur_id == self.context["request"].user.id