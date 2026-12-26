from django.contrib import admin

from .models import ResultatDeclare


@admin.register(ResultatDeclare)
class ResultatDeclareAdmin(admin.ModelAdmin):
    list_display = ("reference", "student", "certification", "issue", "statut", "date_declaration")
    list_filter = ("statut", "issue")
    search_fields = ("reference", "student__email", "certification__code", "certification__nom")
    readonly_fields = ("reference", "date_declaration", "date_validation")
