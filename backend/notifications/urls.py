from django.urls import path

from .views import (
    MarquerToutesLuesView,
    MesNotificationsView,
    NotificationCountView,
    NotificationDetailView,
    SupprimerToutesNotificationsView,
)

app_name = "notifications"

urlpatterns = [
    path("me/notifications/", MesNotificationsView.as_view(), name="mes-notifications"),
    path("me/notifications/non-lues/", NotificationCountView.as_view(), name="notifications-non-lues"),
    path("me/notifications/marquer-toutes-lues/", MarquerToutesLuesView.as_view(), name="marquer-toutes-lues"),
    path("me/notifications/tout-supprimer/", SupprimerToutesNotificationsView.as_view(), name="tout-supprimer"),
    path("me/notifications/<int:pk>/", NotificationDetailView.as_view(), name="notification"),
]
