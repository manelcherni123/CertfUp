from django.urls import path

from .views import MesRecommandationsView

app_name = "recommendations"

urlpatterns = [
    path("me/recommandations/", MesRecommandationsView.as_view(), name="mes-recommandations"),
]
