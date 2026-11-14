from django.urls import path

from .views import (
    AdminDemandeDetailView,
    AdminDemandesView,
    MaDemandeDetailView,
    MesDemandesView,
    MonParcoursItemView,
    MonParcoursView,
)

app_name = "journey"

urlpatterns = [
    path("me/parcours/", MonParcoursView.as_view(), name="mon-parcours"),
    path(
        "me/parcours/<int:pk>/",
        MonParcoursItemView.as_view(),
        name="mon-parcours-item",
    ),
    # US15 / US16 — student exam requests.
    path(
        "me/demandes-examen/",
        MesDemandesView.as_view(),
        name="mes-demandes-examen",
    ),
    path(
        "me/demandes-examen/<int:pk>/",
        MaDemandeDetailView.as_view(),
        name="ma-demande-examen",
    ),
    # Administrator lifecycle (US15 / US16).
    path(
        "admin/demandes-examen/",
        AdminDemandesView.as_view(),
        name="admin-demandes-examen",
    ),
    path(
        "admin/demandes-examen/<int:pk>/",
        AdminDemandeDetailView.as_view(),
        name="admin-demande-examen",
    ),
]
