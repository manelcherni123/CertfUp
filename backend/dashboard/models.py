"""Message d'encouragement personnalisé, mis en cache par signature de progression."""

from django.conf import settings
from django.db import models


SOURCES = [
    ("llm", "IA générative"),
    ("fallback", "Message de motivation"),
]


class MessageEncouragement(models.Model):
    student = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="encouragement",
    )
    titre = models.CharField(max_length=160)
    message = models.TextField()
    source = models.CharField(max_length=20, choices=SOURCES, default="fallback")
    signature = models.CharField(max_length=64)
    date_generation = models.DateTimeField(auto_now=True)
    regenerations = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["student_id"]

    def __str__(self):
        return f"{self.student_id} · {self.titre}"
