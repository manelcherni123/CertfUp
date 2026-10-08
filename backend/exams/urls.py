from rest_framework.routers import DefaultRouter

from .views import MockExamViewSet

app_name = "exams"

router = DefaultRouter()
router.register("admin/examens-blancs", MockExamViewSet, basename="mock-exam")

urlpatterns = router.urls
