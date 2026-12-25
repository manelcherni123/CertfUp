"""Les demandes sont visibles dans l'admin Django en lecture seule.
Leur traitement administratif (US18) est prévu au Sprint 3."""

from django.contrib import admin

from .models import DemandeExamen, HistoriqueStatutDemande


class HistoriqueInline(admin.TabularInline):
    model = HistoriqueStatutDemande
    extra = 0
    can_delete = False
    readonly_fields = ("ancien_statut", "nouveau_statut", "date", "commentaire")


@admin.register(DemandeExamen)
class DemandeExamenAdmin(admin.ModelAdmin):
    list_display = ("reference", "student", "certification", "statut", "date_demande")
    list_filter = ("statut",)
    readonly_fields = [f.name for f in DemandeExamen._meta.fields]
    inlines = [HistoriqueInline]

    def has_add_permission(self, request):
        return False
