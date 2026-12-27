from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("api/v1/", include("accounts.urls")),
    path("api/v1/", include("catalog.urls")),
    path("api/v1/", include("journey.urls")),
    path("api/v1/", include("exams.urls")),
    path("api/v1/", include("favorites.urls")),
    path("api/v1/", include("recommendations.urls")),
    path("api/v1/", include("revision_plans.urls")),
    path("api/v1/", include("exam_requests.urls")),
<<<<<<< HEAD
     path("api/v1/", include("discussions.urls")),
=======
    path("api/v1/", include("results.urls")),
    path("api/v1/", include("notifications.urls")),
    path("api/v1/", include("dashboard.urls")),
    path("api/v1/", include("chatbot.urls")),
>>>>>>> origin/main
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
]
