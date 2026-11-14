from django.contrib import admin

from .models import Certification, Chapitre, ModuleFormation, RessourcePedagogique


class ModuleInline(admin.TabularInline):
    model = ModuleFormation
    extra = 0
    fields = (
        "ordre", "titre", "poids_examen", "poids_pourcent",
        "duree_estimee_minutes", "source", "niveau_confiance", "version_guide",
    )
    readonly_fields = ("niveau_confiance", "version_guide", "date_recuperation")


class ChapitreInline(admin.TabularInline):
    model = Chapitre
    extra = 0
    fields = ("ordre", "titre", "duree_estimee_minutes")


@admin.register(Certification)
class CertificationAdmin(admin.ModelAdmin):
    list_display = ("code", "nom", "fournisseur", "domaine", "statut_verification", "est_active")
    list_filter = ("domaine", "statut_verification", "est_active", "fournisseur")
    search_fields = ("code", "code_examen", "nom", "fournisseur")
    ordering = ("nom", "id")
    inlines = [ModuleInline]
    fieldsets = (
        (None, {"fields": ("code", "code_examen", "nom", "fournisseur", "domaine", "niveau", "est_active")}),
        ("Préparation", {"fields": ("duree_preparation_heures", "duree_preparation_semaines", "competences")}),
        ("Sources officielles", {
            "fields": ("guide_officiel_url", "source_url", "provider_url", "statut_verification"),
            "description": (
                "L'administrateur colle uniquement le lien du guide officiel. "
                "Les modules et poids sont extraits automatiquement — jamais saisis à la main."
            ),
        }),
    )


@admin.register(ModuleFormation)
class ModuleFormationAdmin(admin.ModelAdmin):
    list_display = ("titre", "certification", "ordre", "poids_examen", "poids_pourcent", "source", "niveau_confiance")
    list_filter = ("source", "niveau_confiance")
    search_fields = ("titre", "certification__code", "certification__nom")
    inlines = [ChapitreInline]
    readonly_fields = ("niveau_confiance", "version_guide", "date_recuperation")


@admin.register(Chapitre)
class ChapitreAdmin(admin.ModelAdmin):
    list_display = ("titre", "module", "ordre", "duree_estimee_minutes")
    search_fields = ("titre",)


@admin.register(RessourcePedagogique)
class RessourcePedagogiqueAdmin(admin.ModelAdmin):
    list_display = ("titre", "certification", "type_ressource", "ordre")
    list_filter = ("type_ressource",)
