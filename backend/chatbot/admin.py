from django.contrib import admin

from .models import FAQ


@admin.register(FAQ)
class FAQAdmin(admin.ModelAdmin):
    list_display = ("question", "est_active")
    list_filter = ("est_active",)
    search_fields = ("question", "reponse")
