from django.urls import path

from .views import (
    AdminResultatJustificatifView,
    AdminResultatValidationView,
    AdminResultatsView,
    EligibiliteResultatView,
    MesResultatsView,
    ResultatDetailView,
    ResultatJustificatifView,
)

app_name = "results"

urlpatterns = [
    path("me/resultats/", MesResultatsView.as_view(), name="mes-resultats"),
    path("me/resultats/eligibilite/", EligibiliteResultatView.as_view(), name="eligibilite"),
    path("me/resultats/<int:pk>/justificatif/", ResultatJustificatifView.as_view(), name="justificatif"),
    path("me/resultats/<int:pk>/", ResultatDetailView.as_view(), name="resultat"),
    path("admin/resultats/", AdminResultatsView.as_view(), name="admin-resultats"),
    path("admin/resultats/<int:pk>/justificatif/", AdminResultatJustificatifView.as_view(),
         name="admin-resultat-justificatif"),
    path("admin/resultats/<int:pk>/valider/", AdminResultatValidationView.as_view(), name="admin-resultat-valider"),
]
