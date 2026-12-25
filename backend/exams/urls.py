from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    DemarrerTentativeView,
    ExamenDetailView,
    MesExamensView,
    MesTentativesView,
    MockExamViewSet,
    ReponsesTentativeView,
    SoumettreTentativeView,
    TentativeView,
)

app_name = "exams"

router = DefaultRouter()
router.register("admin/examens-blancs", MockExamViewSet, basename="mock-exam")

urlpatterns = router.urls + [
    path("me/examens-blancs/", MesExamensView.as_view(), name="mes-examens"),
    path("me/examens-blancs/<int:pk>/", ExamenDetailView.as_view(), name="examen-detail"),
    path("me/examens-blancs/<int:pk>/tentatives/", DemarrerTentativeView.as_view(), name="demarrer"),
    path("me/tentatives/", MesTentativesView.as_view(), name="mes-tentatives"),
    path("me/tentatives/<int:pk>/", TentativeView.as_view(), name="tentative"),
    path("me/tentatives/<int:pk>/reponses/", ReponsesTentativeView.as_view(), name="reponses"),
    path("me/tentatives/<int:pk>/soumettre/", SoumettreTentativeView.as_view(), name="soumettre"),
]
