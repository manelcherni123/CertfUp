from django.contrib import admin

from .models import JourneyItem


@admin.register(JourneyItem)
class JourneyItemAdmin(admin.ModelAdmin):
    list_display = ("student", "certification", "statut", "ajoutee_le")
    list_filter = ("statut",)
    search_fields = ("student__email", "certification__code", "certification__nom")
