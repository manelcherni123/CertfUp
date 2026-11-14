from django.contrib import admin

from .models import Favori


@admin.register(Favori)
class FavoriAdmin(admin.ModelAdmin):
    list_display = ("student", "certification", "date_ajout")
    search_fields = ("student__email", "certification__code")
