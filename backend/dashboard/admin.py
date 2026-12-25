from django.contrib import admin

from .models import MessageEncouragement


@admin.register(MessageEncouragement)
class MessageEncouragementAdmin(admin.ModelAdmin):
    list_display = ("student", "titre", "source", "date_generation")
    readonly_fields = ("student", "signature", "date_generation", "regenerations")
