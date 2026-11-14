from django.urls import path

from .views import DemandeDetailView, EligibiliteView, MesDemandesView

app_name = "exam_requests"

urlpatterns = [
    path("me/demandes-examen/", MesDemandesView.as_view(), name="mes-demandes"),
    path("me/demandes-examen/eligibilite/", EligibiliteView.as_view(), name="eligibilite"),
    path("me/demandes-examen/<int:pk>/", DemandeDetailView.as_view(), name="demande"),
]
