from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    MockExamViewSet,
    StudentAttemptDetailView,
    StudentAttemptListView,
    StudentAttemptStartView,
    StudentAttemptSubmitView,
    StudentMockExamDetailView,
    StudentMockExamListView,
)

app_name = "exams"

router = DefaultRouter()
router.register("admin/examens-blancs", MockExamViewSet, basename="mock-exam")

urlpatterns = router.urls + [
    path(
        "me/examens-blancs/",
        StudentMockExamListView.as_view(),
        name="student-mock-exam-list",
    ),
    path(
        "me/examens-blancs/<int:pk>/",
        StudentMockExamDetailView.as_view(),
        name="student-mock-exam-detail",
    ),
    path(
        "me/examens-blancs/<int:pk>/tentatives/",
        StudentAttemptStartView.as_view(),
        name="student-attempt-start",
    ),
    path(
        "me/tentatives/",
        StudentAttemptListView.as_view(),
        name="student-attempt-list",
    ),
    path(
        "me/tentatives/<int:pk>/",
        StudentAttemptDetailView.as_view(),
        name="student-attempt-detail",
    ),
    path(
        "me/tentatives/<int:pk>/soumettre/",
        StudentAttemptSubmitView.as_view(),
        name="student-attempt-submit",
    ),
]
