from django.contrib import admin

from .models import RevisionTask


@admin.register(RevisionTask)
class RevisionTaskAdmin(admin.ModelAdmin):
    list_display = (
        "titre",
        "student",
        "certification",
        "date_prevue",
        "est_terminee",
    )
    list_filter = ("est_terminee", "date_prevue")
    search_fields = ("titre", "student__email", "certification__code")
    autocomplete_fields = ("student", "certification")
