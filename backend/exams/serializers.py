from django.db import transaction
from rest_framework import serializers

from catalog.models import Certification

from .models import MockExam, Option, Question


class OptionReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Option
        fields = ["id", "texte", "est_correcte", "position"]


class QuestionReadSerializer(serializers.ModelSerializer):
    options = OptionReadSerializer(many=True, read_only=True)

    class Meta:
        model = Question
        fields = ["id", "texte", "theme", "explication", "position", "options"]


class _CertificationNestedMixin:
    def get_certification(self, obj):
        return {
            "id": obj.certification_id,
            "code": obj.certification.code,
            "nom": obj.certification.nom,
        }


class MockExamListSerializer(serializers.ModelSerializer):
    certification = serializers.SerializerMethodField()
    nb_questions = serializers.SerializerMethodField()

    class Meta:
        model = MockExam
        fields = [
            "id",
            "certification",
            "titre",
            "duree_minutes",
            "note_reussite",
            "nb_questions",
            "updated_at",
        ]

    def get_certification(self, obj):
        return {
            "id": obj.certification_id,
            "code": obj.certification.code,
            "nom": obj.certification.nom,
        }

    def get_nb_questions(self, obj):
        value = getattr(obj, "nb_questions", None)
        if value is not None:
            return value
        return obj.questions.count()


class MockExamDetailSerializer(MockExamListSerializer):
    questions = QuestionReadSerializer(many=True, read_only=True)

    class Meta(MockExamListSerializer.Meta):
        fields = MockExamListSerializer.Meta.fields + [
            "questions",
            "created_at",
        ]


class OptionWriteSerializer(serializers.Serializer):
    texte = serializers.CharField(max_length=500)
    est_correcte = serializers.BooleanField(default=False)


class QuestionWriteSerializer(serializers.Serializer):
    texte = serializers.CharField()
    theme = serializers.CharField(max_length=100)
    explication = serializers.CharField(
        required=False, allow_blank=True, allow_null=True
    )
    options = OptionWriteSerializer(many=True)

    def validate_options(self, value):
        if not 2 <= len(value) <= 6:
            raise serializers.ValidationError(
                "Chaque question doit comporter entre 2 et 6 options."
            )
        if not any(option.get("est_correcte") for option in value):
            raise serializers.ValidationError(
                "Chaque question doit avoir au moins une réponse correcte."
            )
        return value


class MockExamWriteSerializer(serializers.Serializer):
    certification_id = serializers.PrimaryKeyRelatedField(
        queryset=Certification.objects.all(), source="certification"
    )
    titre = serializers.CharField(max_length=200)
    duree_minutes = serializers.IntegerField(min_value=1, max_value=300)
    note_reussite = serializers.IntegerField(min_value=0, max_value=100)
    questions = QuestionWriteSerializer(many=True, allow_empty=False)

    def validate(self, attrs):
        certification = attrs["certification"]
        qs = MockExam.objects.filter(certification=certification)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                {
                    "certification_id": "Un examen blanc existe déjà pour cette "
                    "certification."
                }
            )
        return attrs

    def create(self, validated_data):
        questions_data = validated_data.pop("questions")
        with transaction.atomic():
            exam = MockExam.objects.create(**validated_data)
            self._save_questions(exam, questions_data)
        return exam

    def update(self, instance, validated_data):
        questions_data = validated_data.pop("questions")
        with transaction.atomic():
            for attr, value in validated_data.items():
                setattr(instance, attr, value)
            instance.save()
            instance.questions.all().delete()
            self._save_questions(instance, questions_data)
        return instance

    @staticmethod
    def _save_questions(exam, questions_data):
        for question_position, question_data in enumerate(questions_data, start=1):
            options_data = question_data.pop("options")
            question = Question.objects.create(
                exam=exam, position=question_position, **question_data
            )
            for option_position, option_data in enumerate(options_data, start=1):
                Option.objects.create(
                    question=question, position=option_position, **option_data
                )
