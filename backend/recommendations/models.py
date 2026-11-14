from django.conf import settings
from django.db import models

from catalog.models import Certification


class Recommandation(models.Model):
    """Résultat calculé par le moteur ``ai_engine.recommender`` (US08).

    Seules les recommandations réellement calculées sont stockées : la table est
    remplacée à chaque nouveau calcul pour l'étudiant concerné.
    """

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="recommandations"
    )
    certification = models.ForeignKey(
        Certification, on_delete=models.CASCADE, related_name="recommandations"
    )
    rang = models.PositiveIntegerField()
    score = models.FloatField(help_text="Score de pertinence calculé, entre 0 et 1.")
    explication = models.TextField()
    details = models.JSONField(default=dict, blank=True)
    date_generation = models.DateTimeField()
    version_modele = models.CharField(max_length=40)
    signature_entrees = models.CharField(max_length=64)

    class Meta:
        ordering = ["student_id", "rang"]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "certification"], name="unique_recommandation"
            )
        ]

    def __str__(self):
        return f"{self.student_id} #{self.rang} {self.certification_id} ({self.score:.2f})"
