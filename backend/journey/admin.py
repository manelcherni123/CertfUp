from django.contrib import admin

from .models import ExamRequest, JourneyItem


@admin.register(JourneyItem)
class JourneyItemAdmin(admin.ModelAdmin):
    list_display = ("student", "certification", "statut", "ajoutee_le")
    list_filter = ("statut",)
    search_fields = ("student__email", "certification__code", "certification__nom")


@admin.register(ExamRequest)
class ExamRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "student", "certification", "statut", "created_at")
    list_filter = ("statut",)
    search_fields = ("student__email", "certification__code", "certification__nom")
    readonly_fields = ("created_at", "updated_at")
