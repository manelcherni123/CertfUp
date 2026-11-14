from django.contrib import admin

from .models import MockExam, Option, Question, ReponseEtudiant, TentativeExamen


class OptionInline(admin.TabularInline):
    model = Option
    extra = 0


class QuestionInline(admin.StackedInline):
    model = Question
    extra = 0


@admin.register(MockExam)
class MockExamAdmin(admin.ModelAdmin):
    list_display = ("titre", "certification", "duree_minutes", "note_reussite", "est_publie")
    search_fields = ("titre", "certification__code", "certification__nom")
    inlines = [QuestionInline]


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("texte", "exam", "theme", "position")
    list_filter = ("theme",)
    inlines = [OptionInline]


@admin.register(TentativeExamen)
class TentativeAdmin(admin.ModelAdmin):
    list_display = ("student", "examen", "statut", "score", "score_max", "pourcentage", "date_debut")
    list_filter = ("statut",)


admin.site.register(ReponseEtudiant)
