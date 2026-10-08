from rest_framework.routers import DefaultRouter

from .views import CertificationViewSet

app_name = "catalog"

router = DefaultRouter()
router.register("certifications", CertificationViewSet, basename="certification")

urlpatterns = router.urls
