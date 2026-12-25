"""Disponibilités, plannings, séances et tâches de révision (US10–US13)."""

from django.conf import settings
from django.db import models
from django.utils import timezone

from catalog.models import Certification, Chapitre, ModuleFormation
from journey.models import ParcoursCertification

JOURS_SEMAINE = [
    (0, "Lundi"),
    (1, "Mardi"),
    (2, "Mercredi"),
    (3, "Jeudi"),
    (4, "Vendredi"),
    (5, "Samedi"),
    (6, "Dimanche"),
]


class Disponibilite(models.Model):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="disponibilites"
    )
    parcours_certification = models.ForeignKey(
        ParcoursCertification, on_delete=models.CASCADE, related_name="disponibilites"
    )
    jour_semaine = models.PositiveSmallIntegerField(choices=JOURS_SEMAINE)
    duree_disponible_minutes = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["parcours_certification_id", "jour_semaine"]
        constraints = [
            models.UniqueConstraint(
                fields=["parcours_certification", "jour_semaine"],
                name="unique_disponibilite_jour",
            )
        ]

    def __str__(self):
        return f"{self.get_jour_semaine_display()} {self.duree_disponible_minutes} min"


STATUTS_PLANNING = [
    ("actif", "Actif"),
    ("archive", "Archivé"),
]

SOURCES_VOLUME = [
    ("programme", "Durées du programme de formation"),
    ("certification", "Volume horaire de la fiche certification"),
    ("etudiant", "Estimation fournie par l'étudiant"),
]


class PlanningRevision(models.Model):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="plannings"
    )
    parcours_certification = models.ForeignKey(
        ParcoursCertification, on_delete=models.CASCADE, related_name="plannings"
    )
    date_generation = models.DateTimeField(default=timezone.now)
    date_debut = models.DateField()
    date_fin_estimee = models.DateField(null=True, blank=True)
    statut = models.CharField(max_length=20, choices=STATUTS_PLANNING, default="actif")
    version = models.PositiveIntegerField(default=1)
    volume_total_minutes = models.PositiveIntegerField(default=0)
    source_volume = models.CharField(max_length=20, choices=SOURCES_VOLUME)
    motif = models.CharField(max_length=40, default="generation")
    parametres = models.JSONField(default=dict, blank=True)
    avertissements = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-version", "-id"]

    def __str__(self):
        return f"Planning v{self.version} ({self.parcours_certification_id})"


class SeanceRevision(models.Model):
    planning = models.ForeignKey(
        PlanningRevision, on_delete=models.CASCADE, related_name="seances"
    )
    date = models.DateField()
    titre = models.CharField(max_length=255)
    description = models.TextField(null=True, blank=True)
    duree_estimee = models.PositiveIntegerField(help_text="Minutes")
    ordre = models.PositiveIntegerField()

    class Meta:
        ordering = ["date", "ordre"]


STATUTS_TACHE = [
    ("a_faire", "À faire"),
    ("en_cours", "En cours"),
    ("terminee", "Terminée"),
]

TYPES_TACHE = [
    ("etude", "Étude"),
    ("revision", "Révision"),
    ("examen_blanc", "Examen blanc"),
]


class TacheRevision(models.Model):
    seance = models.ForeignKey(
        SeanceRevision, on_delete=models.CASCADE, related_name="taches"
    )
    certification = models.ForeignKey(
        Certification, on_delete=models.CASCADE, related_name="taches_revision"
    )
    module = models.ForeignKey(
        ModuleFormation, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    chapitre = models.ForeignKey(
        Chapitre, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    titre = models.CharField(max_length=255)
    description = models.TextField(null=True, blank=True)
    type_tache = models.CharField(max_length=20, choices=TYPES_TACHE, default="etude")
    unite_cle = models.CharField(
        max_length=80, help_text="Identifiant stable de l'unité de travail (traçabilité)."
    )
    date_prevue = models.DateField()
    duree_estimee = models.PositiveIntegerField(help_text="Minutes")
    statut = models.CharField(max_length=20, choices=STATUTS_TACHE, default="a_faire")
    date_realisation = models.DateTimeField(null=True, blank=True)
    ordre = models.PositiveIntegerField()
    reportee_de = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True, related_name="reports"
    )

    class Meta:
        ordering = ["date_prevue", "ordre", "id"]

    @property
    def est_en_retard(self):
        return self.statut != "terminee" and self.date_prevue < timezone.localdate()

    @property
    def statut_affiche(self):
        return "en_retard" if self.est_en_retard else self.statut
