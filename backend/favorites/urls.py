from django.urls import path

from .views import FavoriCertificationView, MesFavorisView

app_name = "favorites"

urlpatterns = [
    path("me/favoris/", MesFavorisView.as_view(), name="mes-favoris"),
    path("me/favoris/<int:certification_id>/", FavoriCertificationView.as_view(),
         name="favori-certification"),
]
