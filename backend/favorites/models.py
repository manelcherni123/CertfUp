"""Favoris (US06, Sprint 1).

Un favori est une certification enregistrée pour être retrouvée plus tard.
Ce n'est PAS le parcours (certification commencée / obtenue, app ``journey``).
"""

from django.conf import settings
from django.db import models

from catalog.models import Certification


class Favori(models.Model):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favoris"
    )
    certification = models.ForeignKey(
        Certification, on_delete=models.CASCADE, related_name="favoris"
    )
    date_ajout = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date_ajout", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "certification"], name="unique_favori_student_certification"
            )
        ]

    def __str__(self):
        return f"{self.student_id} ♥ {self.certification_id}"
