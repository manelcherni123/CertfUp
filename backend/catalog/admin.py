from django.contrib import admin

from .models import Certification


@admin.register(Certification)
class CertificationAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "nom",
        "fournisseur",
        "domaine",
        "niveau",
        "incluse_bourse",
        "est_active",
    )
    list_filter = ("domaine", "niveau", "incluse_bourse", "est_active")
    search_fields = ("code", "nom", "fournisseur")
    ordering = ("nom", "id")
