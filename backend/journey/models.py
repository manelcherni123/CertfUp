from django.conf import settings
from django.db import models

from catalog.models import Certification

STATUTS = [
    ("en_cours", "En cours"),
    ("obtenue", "Obtenue"),
    ("abandonnee", "Abandonnée"),
]


class JourneyItem(models.Model):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="journey_items",
    )
    certification = models.ForeignKey(
        Certification, on_delete=models.CASCADE, related_name="journey_items"
    )
    statut = models.CharField(max_length=20, choices=STATUTS, default="en_cours")
    ajoutee_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-ajoutee_le", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "certification"],
                name="unique_student_certification",
            )
        ]

    def __str__(self):
        return f"{self.student_id} -> {self.certification_id}"
