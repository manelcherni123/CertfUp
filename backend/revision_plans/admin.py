from django.contrib import admin

from .models import Disponibilite, PlanningRevision, SeanceRevision, TacheRevision

admin.site.register(Disponibilite)
admin.site.register(PlanningRevision)
admin.site.register(SeanceRevision)
admin.site.register(TacheRevision)
