"""Parcours de certification (Sprint 2).

Le parcours représente une certification effectivement COMMENCÉE ou OBTENUE.
Il est distinct des favoris (app ``favorites``) : commencer une certification ne
retire jamais un favori.
"""

from django.conf import settings
from django.db import models
from django.utils import timezone

from catalog.models import Certification

STATUTS = [
    ("en_cours", "En cours"),
    ("obtenue", "Obtenue"),
    ("abandonnee", "Abandonnée"),
]

STATUTS_ACTIFS = ("en_cours", "obtenue")


class ParcoursCertification(models.Model):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="parcours",
    )
    certification = models.ForeignKey(
        Certification, on_delete=models.CASCADE, related_name="parcours"
    )
    statut = models.CharField(max_length=20, choices=STATUTS, default="en_cours")
    date_debut = models.DateField(default=timezone.localdate)
    date_obtention = models.DateField(null=True, blank=True)
    # Estimation du volume horaire fournie par l'étudiant lorsque la fiche
    # officielle n'en publie pas (utilisée par le planificateur, toujours
    # signalée comme estimation).
    volume_horaire_estime = models.PositiveIntegerField(null=True, blank=True)
    duree_seance_minutes = models.PositiveIntegerField(null=True, blank=True)
    date_objectif = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "certification"],
                name="unique_student_certification",
            )
        ]

    def __str__(self):
        return f"{self.student_id} -> {self.certification_id} ({self.statut})"
