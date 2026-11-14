from django.urls import path

from .views import (
    AdapterPlanningView,
    DisponibilitesView,
    GenererPlanningView,
    HistoriqueTachesView,
    MesPlanningsView,
    MesTachesView,
    PlanningView,
    TacheView,
)

app_name = "revision_plans"

urlpatterns = [
    path("me/parcours/<int:pk>/disponibilites/", DisponibilitesView.as_view(), name="disponibilites"),
    path("me/parcours/<int:pk>/planning/", PlanningView.as_view(), name="planning"),
    path("me/parcours/<int:pk>/planning/generer/", GenererPlanningView.as_view(), name="generer"),
    path("me/parcours/<int:pk>/planning/adapter/", AdapterPlanningView.as_view(), name="adapter"),
    path("me/plannings/", MesPlanningsView.as_view(), name="mes-plannings"),
    path("me/taches/", MesTachesView.as_view(), name="mes-taches"),
    path("me/taches/historique/", HistoriqueTachesView.as_view(), name="historique-taches"),
    path("me/taches/<int:pk>/", TacheView.as_view(), name="tache"),
]
