from django.contrib import admin

from .models import AttemptAnswer, ExamAttempt, MockExam, Option, Question


class OptionInline(admin.TabularInline):
    model = Option
    extra = 0


class QuestionInline(admin.StackedInline):
    model = Question
    extra = 0


@admin.register(MockExam)
class MockExamAdmin(admin.ModelAdmin):
    list_display = ("titre", "certification", "duree_minutes", "note_reussite")
    search_fields = ("titre", "certification__code", "certification__nom")
    inlines = [QuestionInline]


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("texte", "exam", "theme", "position")
    list_filter = ("theme",)
    inlines = [OptionInline]


class AttemptAnswerInline(admin.TabularInline):
    model = AttemptAnswer
    extra = 0
    readonly_fields = ("question", "selected_option", "est_correcte")


@admin.register(ExamAttempt)
class ExamAttemptAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "student",
        "exam",
        "statut",
        "score",
        "reussi",
        "submitted_at",
    )
    list_filter = ("statut", "reussi")
    search_fields = ("student__email", "exam__titre")
    readonly_fields = (
        "nb_questions",
        "nb_correctes",
        "score",
        "reussi",
        "started_at",
        "submitted_at",
    )
    inlines = [AttemptAnswerInline]
