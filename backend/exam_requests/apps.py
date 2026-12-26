from django.apps import AppConfig


class ExamRequestsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "exam_requests"

    def ready(self):
        from . import signals  # noqa: F401
