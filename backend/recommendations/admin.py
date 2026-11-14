from django.contrib import admin

from .models import Recommandation


@admin.register(Recommandation)
class RecommandationAdmin(admin.ModelAdmin):
    list_display = ("student", "rang", "certification", "score", "version_modele", "date_generation")
    readonly_fields = [f.name for f in Recommandation._meta.fields]
