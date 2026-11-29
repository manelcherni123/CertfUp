from django.contrib import admin

from .models import Certification, Chapitre, ModuleFormation, RessourcePedagogique


class ModuleInline(admin.TabularInline):
    model = ModuleFormation
    extra = 0
    fields = ("ordre", "titre", "poids_examen", "poids_pourcent", "duree_estimee_minutes", "source", "niveau_confiance")


@admin.register(Certification)
class CertificationAdmin(admin.ModelAdmin):
    list_display = ("code", "nom", "fournisseur", "domaine", "statut_verification", "est_active")
    list_filter = ("domaine", "statut_verification", "est_active", "fournisseur")
    search_fields = ("code", "code_examen", "nom", "fournisseur")
    ordering = ("nom", "id")
    inlines = [ModuleInline]


@admin.register(ModuleFormation)
class ModuleAdmin(admin.ModelAdmin):
    list_display = ("titre", "certification", "ordre", "poids_examen", "poids_pourcent", "source", "niveau_confiance")
    list_filter = ("source",)


admin.site.register(Chapitre)
admin.site.register(RessourcePedagogique)
