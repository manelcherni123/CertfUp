"""Demandes de passage d'examen officiel (US15, US16).

Sprint 2 couvre la création et la consultation. Le traitement administratif
(changement de statut) relève de US18 au Sprint 3 : aucun écran ni endpoint
étudiant ne modifie le statut, et rien n'est simulé.
"""

from django.conf import settings
from django.db import models

from catalog.models import Certification
from journey.models import ParcoursCertification

STATUTS_DEMANDE = [
    ("soumise", "Soumise"),
    ("en_attente", "En attente"),
    ("en_cours_traitement", "En cours de traitement"),
    ("acceptee", "Acceptée"),
    ("refusee", "Refusée"),
]

STATUTS_OUVERTS = ("soumise", "en_attente", "en_cours_traitement")


class DemandeExamen(models.Model):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="demandes_examen"
    )
    certification = models.ForeignKey(
        Certification, on_delete=models.PROTECT, related_name="demandes_examen"
    )
    parcours_certification = models.ForeignKey(
        ParcoursCertification, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="demandes_examen",
    )
    reference = models.CharField(max_length=30, unique=True, null=True, blank=True)
    code_certification = models.CharField(max_length=40)
    date_demande = models.DateTimeField(auto_now_add=True)
    date_souhaitee = models.DateField(null=True, blank=True)
    statut = models.CharField(max_length=30, choices=STATUTS_DEMANDE, default="soumise")
    informations_complementaires = models.TextField(null=True, blank=True)
    commentaire_administration = models.TextField(null=True, blank=True)
    date_mise_a_jour = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date_demande", "-id"]

    def __str__(self):
        return self.reference or f"Demande {self.pk}"


class HistoriqueStatutDemande(models.Model):
    demande = models.ForeignKey(
        DemandeExamen, on_delete=models.CASCADE, related_name="historique"
    )
    ancien_statut = models.CharField(max_length=30, null=True, blank=True)
    nouveau_statut = models.CharField(max_length=30, choices=STATUTS_DEMANDE)
    date = models.DateTimeField(auto_now_add=True)
    commentaire = models.TextField(null=True, blank=True)

    class Meta:
        ordering = ["date", "id"]
