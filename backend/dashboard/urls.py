from django.urls import path

from .views import AdminTableauDeBordView, EncouragementView, TableauDeBordView

app_name = "dashboard"

urlpatterns = [
    path("admin/tableau-de-bord/", AdminTableauDeBordView.as_view(), name="admin-tableau-de-bord"),
    path("me/tableau-de-bord/", TableauDeBordView.as_view(), name="tableau-de-bord"),
    path("me/encouragement/", EncouragementView.as_view(), name="encouragement"),
    path("me/encouragement/regenerer/", EncouragementView.as_view(), name="encouragement-regenerer"),
]
