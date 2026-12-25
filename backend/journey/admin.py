from django.contrib import admin

from .models import ParcoursCertification


@admin.register(ParcoursCertification)
class ParcoursCertificationAdmin(admin.ModelAdmin):
    list_display = ("student", "certification", "statut", "date_debut", "date_obtention")
    list_filter = ("statut",)
    search_fields = ("student__email", "certification__code", "certification__nom")
