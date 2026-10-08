from django.urls import path

from .views import MonParcoursView

app_name = "journey"

urlpatterns = [
    path("me/parcours/", MonParcoursView.as_view(), name="mon-parcours"),
]
