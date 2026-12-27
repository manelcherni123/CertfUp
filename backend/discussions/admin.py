from django.contrib import admin

from .models import Message


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ["id", "certification", "auteur", "date_publication"]
    search_fields = ["contenu", "auteur__email", "certification__nom"]
    raw_id_fields = ["certification", "auteur"]
    readonly_fields = ["date_publication"]