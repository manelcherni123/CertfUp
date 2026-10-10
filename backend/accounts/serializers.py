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

STUDENT_FIELDS = ["niveau_etude", "filiere", "centres_interet", "objectifs_carriere"]


class CentresInteretField(serializers.Field):
    """Exposes a comma-separated model field as a validated list of domain codes."""

    default_error_messages = {
        "not_a_list": "Les centres d'intérêt doivent être fournis sous forme de liste.",
        "invalid_choice": "Centre d'intérêt invalide : « {code} ».",
        "too_many": "Vous pouvez sélectionner au maximum {max} centres d'intérêt.",
        "duplicate": "Les centres d'intérêt ne doivent pas contenir de doublons.",
    }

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

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "role",
            "niveau_etude",
            "filiere",
            "centres_interet",
            "objectifs_carriere",
        ]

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
    niveau_etude = serializers.ChoiceField(choices=NIVEAUX_ETUDE)
    filiere = serializers.ChoiceField(choices=FILIERES)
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
    centres_interet = CentresInteretField(required=False)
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
        ]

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
