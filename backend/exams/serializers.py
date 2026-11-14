from django.db import transaction
from rest_framework import serializers

from catalog.models import Certification

from .models import AttemptAnswer, ExamAttempt, MockExam, Option, Question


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


# ---------------------------------------------------------------------------
# US14 — Student exam taking / correction
# Correct answers (``est_correcte``) are NEVER exposed before submission.
# ---------------------------------------------------------------------------


class StudentOptionSerializer(serializers.ModelSerializer):
    """An answer option as shown while taking the exam (no correct flag)."""

    class Meta:
        model = Option
        fields = ["id", "texte", "position"]


class StudentQuestionSerializer(serializers.ModelSerializer):
    options = StudentOptionSerializer(many=True, read_only=True)

    class Meta:
        model = Question
        fields = ["id", "texte", "theme", "position", "options"]


class StudentMockExamListSerializer(serializers.ModelSerializer):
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


class StudentMockExamDetailSerializer(StudentMockExamListSerializer):
    questions = StudentQuestionSerializer(many=True, read_only=True)

    class Meta(StudentMockExamListSerializer.Meta):
        fields = StudentMockExamListSerializer.Meta.fields + ["questions"]


class AttemptStartSerializer(serializers.ModelSerializer):
    exam = StudentMockExamDetailSerializer(read_only=True)

    class Meta:
        model = ExamAttempt
        fields = ["id", "statut", "started_at", "exam"]


class AnswerInputSerializer(serializers.Serializer):
    question_id = serializers.IntegerField()
    option_id = serializers.IntegerField(required=False, allow_null=True)


class SubmitAnswersSerializer(serializers.Serializer):
    answers = AnswerInputSerializer(many=True, allow_empty=False)


class AttemptCorrectionSerializer(serializers.ModelSerializer):
    """Full result of a submitted attempt, including the correction."""

    exam = StudentMockExamListSerializer(read_only=True)
    correction = serializers.SerializerMethodField()

    class Meta:
        model = ExamAttempt
        fields = [
            "id",
            "statut",
            "exam",
            "nb_questions",
            "nb_correctes",
            "score",
            "reussi",
            "started_at",
            "submitted_at",
            "correction",
        ]

    def get_correction(self, obj):
        answers = {
            answer.question_id: answer
            for answer in obj.answers.select_related("selected_option")
        }
        correction = []
        for question in obj.exam.questions.prefetch_related("options"):
            correct = next(
                (option for option in question.options.all() if option.est_correcte),
                None,
            )
            answer = answers.get(question.id)
            selected = answer.selected_option if answer else None
            correction.append(
                {
                    "question_id": question.id,
                    "texte": question.texte,
                    "theme": question.theme,
                    "explication": question.explication or "",
                    "selected_option": (
                        {"id": selected.id, "texte": selected.texte}
                        if selected
                        else None
                    ),
                    "correct_option": (
                        {"id": correct.id, "texte": correct.texte}
                        if correct
                        else None
                    ),
                    "est_correcte": bool(answer and answer.est_correcte),
                }
            )
        return correction


class AttemptSummarySerializer(serializers.ModelSerializer):
    """Compact representation for the student's attempt history."""

    exam = StudentMockExamListSerializer(read_only=True)

    class Meta:
        model = ExamAttempt
        fields = [
            "id",
            "statut",
            "exam",
            "nb_questions",
            "nb_correctes",
            "score",
            "reussi",
            "started_at",
            "submitted_at",
        ]
