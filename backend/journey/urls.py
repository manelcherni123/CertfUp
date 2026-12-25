from django.urls import path

from .views import (
    AccueilEtudiantView,
    CommencerCertificationView,
    MonParcoursItemView,
    MonParcoursView,
)

app_name = "journey"

urlpatterns = [
    path("me/accueil/", AccueilEtudiantView.as_view(), name="accueil"),
    path("me/parcours/", MonParcoursView.as_view(), name="mon-parcours"),
    path("me/parcours/commencer/", CommencerCertificationView.as_view(), name="commencer"),
    path("me/parcours/<int:pk>/", MonParcoursItemView.as_view(), name="mon-parcours-item"),
]
