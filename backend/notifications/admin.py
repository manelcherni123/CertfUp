from django.contrib import admin

from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("student", "audience", "type", "titre", "lue", "date_creation")
    list_filter = ("audience", "type", "lue")
    search_fields = ("titre", "message", "student__email")
    readonly_fields = ("student", "audience", "type", "titre", "message", "demande", "action_url", "date_creation", "date_lecture")
