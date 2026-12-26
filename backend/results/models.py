"""Déclaration et validation des résultats d'examen de certification (US21, US22, US23)."""

from django.conf import settings
from django.db import models

from catalog.models import Certification
from exam_requests.models import DemandeExamen
from journey.models import ParcoursCertification

STATUTS_VALIDATION = [
    ("en_attente", "En attente de validation"),
    ("valide", "Validé"),
    ("refuse", "Refusé"),
]

ISSUES = [
    ("reussi", "Réussi"),
    ("non_reussi", "Non réussi"),
]


class ResultatDeclare(models.Model):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="resultats_declares"
    )
    certification = models.ForeignKey(
        Certification, on_delete=models.PROTECT, related_name="resultats_declares"
    )
    demande = models.ForeignKey(
        DemandeExamen, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="resultats",
    )
    parcours = models.ForeignKey(
        ParcoursCertification, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="resultats",
    )
    reference = models.CharField(max_length=30, unique=True, null=True, blank=True)
    issue = models.CharField(max_length=20, choices=ISSUES)
    score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    date_examen = models.DateField()
    reference_attestation = models.CharField(max_length=120, null=True, blank=True)
    justificatif = models.FileField(
        upload_to="resultats/justificatifs/", max_length=255, null=True, blank=True
    )
    commentaire_etudiant = models.TextField(null=True, blank=True)
    statut = models.CharField(max_length=20, choices=STATUTS_VALIDATION, default="en_attente")
    commentaire_administration = models.TextField(null=True, blank=True)
    date_declaration = models.DateTimeField(auto_now_add=True)
    date_validation = models.DateTimeField(null=True, blank=True)
    valide_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="resultats_valides",
    )

    class Meta:
        ordering = ["-date_declaration", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "certification"],
                condition=models.Q(statut__in=["en_attente", "valide"]),
                name="unique_resultat_actif_par_certification",
            ),
        ]

    def __str__(self):
        return self.reference or f"Résultat {self.pk}"
