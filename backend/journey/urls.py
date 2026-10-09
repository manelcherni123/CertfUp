from django.urls import path

from .views import MonParcoursItemView, MonParcoursView

app_name = "journey"

urlpatterns = [
    path("me/parcours/", MonParcoursView.as_view(), name="mon-parcours"),
    path(
        "me/parcours/<int:pk>/",
        MonParcoursItemView.as_view(),
        name="mon-parcours-item",
    ),
]
