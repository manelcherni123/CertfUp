from django.contrib import admin

from .models import MockExam, Option, Question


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
