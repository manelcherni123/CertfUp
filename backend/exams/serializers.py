from django.db import transaction
from rest_framework import serializers

from catalog.models import Certification

from .models import MockExam, Option, Question, TentativeExamen

# ---------------------------------------------------------------------------
# Administration (US07) — the admin sees the correct answers.
# ---------------------------------------------------------------------------


class OptionReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Option
        fields = ["id", "texte", "est_correcte", "position"]


class QuestionReadSerializer(serializers.ModelSerializer):
    options = OptionReadSerializer(many=True, read_only=True)

    class Meta:
        model = Question
        fields = ["id", "texte", "theme", "explication", "position", "options"]


def certification_summary(cert):
    return {"id": cert.id, "code": cert.code, "nom": cert.nom, "fournisseur": cert.fournisseur,
            "domaine": cert.domaine}


class MockExamListSerializer(serializers.ModelSerializer):
    certification = serializers.SerializerMethodField()
    nb_questions = serializers.SerializerMethodField()
    nb_tentatives = serializers.SerializerMethodField()

    class Meta:
        model = MockExam
        fields = ["id", "certification", "titre", "consignes", "duree_minutes", "note_reussite",
                  "est_publie", "nb_questions", "nb_tentatives", "updated_at"]

    def get_certification(self, obj):
        return certification_summary(obj.certification)

    def get_nb_questions(self, obj):
        if hasattr(obj, "nb_questions"):
            return obj.nb_questions or 0
        return obj.questions.count()

    def get_nb_tentatives(self, obj):
        if hasattr(obj, "nb_tentatives"):
            return obj.nb_tentatives or 0
        return obj.tentatives.count()


class MockExamDetailSerializer(MockExamListSerializer):
    questions = QuestionReadSerializer(many=True, read_only=True)

    class Meta(MockExamListSerializer.Meta):
        fields = MockExamListSerializer.Meta.fields + ["questions", "created_at"]


class OptionWriteSerializer(serializers.Serializer):
    id = serializers.IntegerField(required=False, allow_null=True)
    texte = serializers.CharField(max_length=500)
    est_correcte = serializers.BooleanField(default=False)


class QuestionWriteSerializer(serializers.Serializer):
    id = serializers.IntegerField(required=False, allow_null=True)
    texte = serializers.CharField()
    theme = serializers.CharField(max_length=100)
    explication = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    options = OptionWriteSerializer(many=True)

    def validate_options(self, value):
        if not 2 <= len(value) <= 6:
            raise serializers.ValidationError("Chaque question doit comporter entre 2 et 6 options.")
        if not any(option.get("est_correcte") for option in value):
            raise serializers.ValidationError(
                "Chaque question doit avoir au moins une réponse correcte."
            )
        texts = [option["texte"].strip().lower() for option in value]
        if len(texts) != len(set(texts)):
            raise serializers.ValidationError("Deux options d'une même question sont identiques.")
        return value


class MockExamWriteSerializer(serializers.Serializer):
    certification_id = serializers.PrimaryKeyRelatedField(
        queryset=Certification.objects.all(), source="certification"
    )
    titre = serializers.CharField(max_length=200)
    consignes = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    duree_minutes = serializers.IntegerField(min_value=1, max_value=300)
    note_reussite = serializers.IntegerField(min_value=0, max_value=100)
    est_publie = serializers.BooleanField(default=True)
    questions = QuestionWriteSerializer(many=True, allow_empty=False)

    def validate(self, attrs):
        qs = MockExam.objects.filter(certification=attrs["certification"],
                                     titre__iexact=attrs["titre"].strip())
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                {"titre": "Un examen blanc portant ce titre existe déjà pour cette certification."}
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
            self._save_questions(instance, questions_data)
        return instance

    @staticmethod
    def _save_questions(exam, questions_data):
        """Updates questions/options in place when an id is given (keeps attempt
        history consistent), creates the new ones and deletes the removed ones.
        Positions follow the order of the payload."""
        existing = {q.id: q for q in exam.questions.all()}
        kept = set()
        for position, question_data in enumerate(questions_data, start=1):
            options_data = question_data.pop("options")
            question_id = question_data.pop("id", None)
            question = existing.get(question_id)
            if question is None:
                question = Question(exam=exam)
            for key, value in question_data.items():
                setattr(question, key, value)
            question.position = position
            question.save()
            kept.add(question.id)
            current_options = {o.id: o for o in question.options.all()}
            kept_options = set()
            for option_position, option_data in enumerate(options_data, start=1):
                option_id = option_data.pop("id", None)
                option = current_options.get(option_id) or Option(question=question)
                option.texte = option_data["texte"]
                option.est_correcte = option_data.get("est_correcte", False)
                option.position = option_position
                option.save()
                kept_options.add(option.id)
            question.options.exclude(id__in=kept_options).delete()
        exam.questions.exclude(id__in=kept).delete()


# ---------------------------------------------------------------------------
# Étudiant (US14) — correct answers are NEVER exposed before submission.
# ---------------------------------------------------------------------------


class StudentOptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Option
        fields = ["id", "texte", "position"]


class StudentQuestionSerializer(serializers.ModelSerializer):
    options = StudentOptionSerializer(many=True, read_only=True)
    type_reponse = serializers.SerializerMethodField()
    nb_reponses_attendues = serializers.SerializerMethodField()

    class Meta:
        model = Question
        fields = ["id", "texte", "theme", "position", "type_reponse", "nb_reponses_attendues",
                  "options"]

    def _count(self, obj):
        return sum(1 for o in obj.options.all() if o.est_correcte)

    def get_type_reponse(self, obj):
        return "multiple" if self._count(obj) > 1 else "unique"

    def get_nb_reponses_attendues(self, obj):
        return self._count(obj)


class TentativeSummarySerializer(serializers.ModelSerializer):
    examen = serializers.SerializerMethodField()
    statut_label = serializers.CharField(source="get_statut_display", read_only=True)

    class Meta:
        model = TentativeExamen
        fields = ["id", "examen", "date_debut", "date_limite", "date_soumission", "score",
                  "score_max", "pourcentage", "note_reussite", "statut", "statut_label",
                  "duree_effective_secondes", "soumise_automatiquement"]

    def get_examen(self, obj):
        return {"id": obj.examen_id, "titre": obj.examen.titre,
                "certification": certification_summary(obj.examen.certification)}


class ReponseInputSerializer(serializers.Serializer):
    question_id = serializers.IntegerField()
    option_ids = serializers.ListField(child=serializers.IntegerField(), allow_empty=True)


class ReponsesPayloadSerializer(serializers.Serializer):
    reponses = ReponseInputSerializer(many=True, required=False)
