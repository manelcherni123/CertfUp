from django.urls import path

from .views import (
    AdminDemandeDetailView,
    AdminDemandesView,
    DemandeDetailView,
    EligibiliteView,
    MesDemandesView,
)

app_name = "exam_requests"

urlpatterns = [
    path("me/demandes-examen/", MesDemandesView.as_view(), name="mes-demandes"),
    path("me/demandes-examen/eligibilite/", EligibiliteView.as_view(), name="eligibilite"),
    path("me/demandes-examen/<int:pk>/", DemandeDetailView.as_view(), name="demande"),
    path("admin/demandes-examen/", AdminDemandesView.as_view(), name="admin-demandes"),
    path("admin/demandes-examen/<int:pk>/", AdminDemandeDetailView.as_view(), name="admin-demande"),
]
