"""Notifications persistantes destinées aux étudiants et aux administrateurs (US24)."""

from django.conf import settings
from django.db import models
from django.db.models import Q

from exam_requests.models import DemandeExamen
from results.models import ResultatDeclare

AUDIENCES = [
    ("student", "Étudiant"),
    ("admin", "Administration"),
]

TYPES_NOTIFICATION = [
    ("demande_acceptee", "Demande acceptée"),
    ("demande_refusee", "Demande refusée"),
    ("demande_statut", "Changement de statut"),
    ("commentaire_admin", "Commentaire de l'administration"),
    ("nouvelle_demande_examen", "Nouvelle demande d'examen"),
    ("nouveau_resultat", "Nouveau résultat déclaré"),
    ("resultat_valide", "Résultat validé"),
    ("resultat_refuse", "Résultat refusé"),
    ("autre", "Autre"),
]


class Notification(models.Model):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
        verbose_name="destinataire",
    )
    audience = models.CharField(max_length=10, choices=AUDIENCES, default="student", db_index=True)
    type = models.CharField(max_length=30, choices=TYPES_NOTIFICATION, default="autre")
    titre = models.CharField(max_length=200)
    message = models.TextField()
    demande = models.ForeignKey(
        DemandeExamen,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="notifications",
    )
    resultat = models.ForeignKey(
        ResultatDeclare,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="notifications",
    )
    action_url = models.CharField(max_length=255, null=True, blank=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    lue = models.BooleanField(default=False)
    date_lecture = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-date_creation", "-id"]
        indexes = [
            models.Index(fields=["student", "audience", "lue", "-date_creation"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "demande"],
                condition=Q(type="nouvelle_demande_examen"),
                name="unique_nouvelle_demande_par_admin",
            ),
        ]

    def __str__(self):
        return f"{self.student_id} · {self.titre}"

    @property
    def destinataire(self):
        return self.student

    @property
    def type_label(self):
        return dict(TYPES_NOTIFICATION).get(self.type, self.type)
