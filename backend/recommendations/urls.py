from django.urls import path

from .views import MaTacheRevisionView, MesTachesRevisionView

app_name = "recommendations"

urlpatterns = [
    path(
        "me/taches-revision/",
        MesTachesRevisionView.as_view(),
        name="mes-taches-revision",
    ),
    path(
        "me/taches-revision/<int:pk>/",
        MaTacheRevisionView.as_view(),
        name="ma-tache-revision",
    ),
]
