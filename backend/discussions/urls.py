from django.urls import path

from .views import MesCanauxView, MessagesCertificationView

app_name = "discussions"

urlpatterns = [
    path("certifications/<int:certification_id>/messages/", MessagesCertificationView.as_view(),
         name="messages-certification"),
    path("me/discussions/", MesCanauxView.as_view(), name="mes-discussions"),
]