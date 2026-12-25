from rest_framework.routers import DefaultRouter

from .views import CertificationViewSet, ChapitreViewSet, ModuleViewSet, RessourceViewSet

app_name = "catalog"

router = DefaultRouter()
router.register("certifications", CertificationViewSet, basename="certification")
router.register("admin/modules", ModuleViewSet, basename="admin-module")
router.register("admin/chapitres", ChapitreViewSet, basename="admin-chapitre")
router.register("admin/ressources", RessourceViewSet, basename="admin-ressource")

urlpatterns = router.urls
