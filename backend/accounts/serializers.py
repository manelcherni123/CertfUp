from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .constants import (
    DOMAINE_CODES,
    FILIERES,
    MAX_CENTRES_INTERET,
    NIVEAUX_ETUDE,
)
from .models import User

STUDENT_FIELDS = ["niveau_etude", "filiere", "centres_interet", "objectifs_carriere",
                  "competences"]

MAX_COMPETENCES = 20


class CompetencesField(serializers.Field):
    """Student skills: list of short strings stored one per line."""

    default_error_messages = {
        "not_a_list": "Les compétences doivent être fournies sous forme de liste.",
        "too_many": "Vous pouvez indiquer au maximum {max} compétences.",
        "too_long": "Chaque compétence doit faire au plus 80 caractères.",
    }

    def get_attribute(self, instance):
        # DRF skips to_representation() for None: always expose a list.
        value = super().get_attribute(instance)
        return "" if value is None else value

    def to_representation(self, value):
        if not value:
            return []
        return [line.strip() for line in str(value).splitlines() if line.strip()]

    def to_internal_value(self, data):
        if data is None:
            return None
        if not isinstance(data, list) or not all(isinstance(i, str) for i in data):
            self.fail("not_a_list")
        items = []
        for item in data:
            item = item.strip()
            if not item or item.lower() in [i.lower() for i in items]:
                continue
            if len(item) > 80:
                self.fail("too_long")
            items.append(item)
        if len(items) > MAX_COMPETENCES:
            self.fail("too_many", max=MAX_COMPETENCES)
        return "\n".join(items) if items else None


class CentresInteretField(serializers.Field):
    """Exposes a comma-separated model field as a validated list of domain codes."""

    default_error_messages = {
        "not_a_list": "Les centres d'intérêt doivent être fournis sous forme de liste.",
        "invalid_choice": "Centre d'intérêt invalide : « {code} ».",
        "too_many": "Vous pouvez sélectionner au maximum {max} centres d'intérêt.",
        "duplicate": "Les centres d'intérêt ne doivent pas contenir de doublons.",
    }

    def get_attribute(self, instance):
        # DRF skips to_representation() for None: always expose a list.
        value = super().get_attribute(instance)
        return "" if value is None else value

    def to_representation(self, value):
        if not value:
            return []
        return [code for code in str(value).split(",") if code]

    def to_internal_value(self, data):
        if data is None:
            return None
        if not isinstance(data, list):
            self.fail("not_a_list")

        cleaned = []
        for item in data:
            if not isinstance(item, str):
                self.fail("not_a_list")
            code = item.strip()
            if not code:
                continue
            if code not in DOMAINE_CODES:
                self.fail("invalid_choice", code=code)
            if code in cleaned:
                self.fail("duplicate")
            cleaned.append(code)

        if len(cleaned) > MAX_CENTRES_INTERET:
            self.fail("too_many", max=MAX_CENTRES_INTERET)

        return ",".join(cleaned) if cleaned else None


class UserReadSerializer(serializers.ModelSerializer):
    centres_interet = CentresInteretField()
    objectifs_carriere = serializers.CharField(allow_blank=True, allow_null=True)
    competences = CompetencesField()
    role_label = serializers.CharField(source="get_role_display", read_only=True)
    profil_manquants = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "role",
            "role_label",
            "niveau_etude",
            "filiere",
            "centres_interet",
            "objectifs_carriere",
            "competences",
            "avatar_style",
            "date_joined",
            "profil_manquants",
        ]

    def get_profil_manquants(self, obj):
        if obj.role != "student":
            return []
        missing = []
        if not obj.niveau_etude:
            missing.append("niveau_etude")
        if not obj.filiere:
            missing.append("filiere")
        if not obj.get_centres_interet():
            missing.append("centres_interet")
        if not (obj.objectifs_carriere or "").strip():
            missing.append("objectifs_carriere")
        return missing

    def to_representation(self, instance):
        data = super().to_representation(instance)
        for key in ("niveau_etude", "filiere", "objectifs_carriere"):
            if data.get(key) is None:
                data[key] = ""
        return data


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(write_only=True, style={"input_type": "password"})
    password_confirm = serializers.CharField(
        write_only=True, style={"input_type": "password"}
    )
    first_name = serializers.CharField(max_length=100)
    last_name = serializers.CharField(max_length=100)
    # US02 : seuls prénom, nom, email et mot de passe sont obligatoires ; le
    # reste du profil peut être complété plus tard (US03).
    niveau_etude = serializers.ChoiceField(choices=NIVEAUX_ETUDE, required=False, allow_null=True)
    filiere = serializers.ChoiceField(choices=FILIERES, required=False, allow_null=True)
    centres_interet = CentresInteretField(required=False)
    objectifs_carriere = serializers.CharField(
        max_length=1000, allow_blank=True, allow_null=True, required=False
    )

    def validate_email(self, value):
        value = value.lower()
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError(
                "Un compte existe déjà avec cet email."
            )
        allowed = getattr(settings, "ALLOWED_EMAIL_DOMAINS", [])
        if allowed:
            domain = value.split("@")[-1]
            if domain not in allowed:
                raise serializers.ValidationError(
                    "Ce domaine email n'est pas autorisé pour l'inscription."
                )
        return value

    def validate(self, attrs):
        password = attrs.get("password")
        if password != attrs.get("password_confirm"):
            raise serializers.ValidationError(
                {"password_confirm": "Les mots de passe ne correspondent pas."}
            )
        candidate = User(
            email=attrs.get("email", ""),
            first_name=attrs.get("first_name", ""),
            last_name=attrs.get("last_name", ""),
        )
        try:
            validate_password(password, user=candidate)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)})
        return attrs

    def create(self, validated_data):
        validated_data.pop("password_confirm", None)
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.role = "student"
        user.set_password(password)
        user.save()
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, style={"input_type": "password"})


class ProfileUpdateSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(max_length=254)
    first_name = serializers.CharField(max_length=100)
    last_name = serializers.CharField(max_length=100)
    centres_interet = CentresInteretField(required=False)
    competences = CompetencesField(required=False)
    avatar_style = serializers.IntegerField(min_value=0, max_value=7, required=False)
    objectifs_carriere = serializers.CharField(
        max_length=1000, allow_blank=True, allow_null=True, required=False
    )

    class Meta:
        model = User
        fields = [
            "email",
            "first_name",
            "last_name",
            "niveau_etude",
            "filiere",
            "centres_interet",
            "objectifs_carriere",
            "competences",
            "avatar_style",
        ]

    def validate_first_name(self, value):
        if not value.strip():
            raise serializers.ValidationError("Le prénom est obligatoire.")
        return value.strip()

    def validate_last_name(self, value):
        if not value.strip():
            raise serializers.ValidationError("Le nom est obligatoire.")
        return value.strip()

    def validate_email(self, value):
        value = value.lower()
        user = self.instance
        if user and User.objects.filter(email=value).exclude(pk=user.pk).exists():
            raise serializers.ValidationError("Un compte existe déjà avec cet email.")
        allowed = getattr(settings, "ALLOWED_EMAIL_DOMAINS", [])
        if allowed:
            domain = value.split("@")[-1]
            if domain not in allowed:
                raise serializers.ValidationError(
                    "Ce domaine email n'est pas autorisé."
                )
        return value

    def validate(self, attrs):
        user = self.instance
        if user and user.role != "student":
            provided = [field for field in STUDENT_FIELDS if field in self.initial_data]
            if provided:
                raise serializers.ValidationError(
                    "Les champs de profil étudiant ne sont pas modifiables "
                    "pour un administrateur."
                )
        return attrs


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)
    new_password_confirm = serializers.CharField(write_only=True)

    def validate_old_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("L'ancien mot de passe est incorrect.")
        return value

    def validate(self, attrs):
        if attrs["new_password"] != attrs["new_password_confirm"]:
            raise serializers.ValidationError(
                {"new_password_confirm": "Les mots de passe ne correspondent pas."}
            )
        try:
            validate_password(attrs["new_password"], user=self.context["request"].user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"new_password": list(exc.messages)})
        return attrs
