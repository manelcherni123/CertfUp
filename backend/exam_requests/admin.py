"""Les demandes sont traitées par l'administration Django (US18).

Tout changement de statut ou de commentaire déclenche automatiquement
l'historique et la notification de l'étudiant (voir ``signals.py``).
"""

from django.contrib import admin

from .models import DemandeExamen, HistoriqueStatutDemande

EDITABLE_FIELDS = {"statut", "commentaire_administration"}


class HistoriqueInline(admin.TabularInline):
    model = HistoriqueStatutDemande
    extra = 0
    can_delete = False
    readonly_fields = ("ancien_statut", "nouveau_statut", "date", "commentaire")


@admin.register(DemandeExamen)
class DemandeExamenAdmin(admin.ModelAdmin):
    list_display = ("reference", "student", "certification", "statut", "date_demande")
    list_filter = ("statut",)
    readonly_fields = [f.name for f in DemandeExamen._meta.fields if f.name not in EDITABLE_FIELDS]
    inlines = [HistoriqueInline]

    def has_add_permission(self, request):
        return False
