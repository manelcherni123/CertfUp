from django.conf import settings
from django.db import models

from catalog.models import Certification


class MockExam(models.Model):
    """Examen blanc (US07). Plusieurs examens peuvent exister par certification."""

    certification = models.ForeignKey(
        Certification, on_delete=models.CASCADE, related_name="mock_exams"
    )
    titre = models.CharField(max_length=200)
    consignes = models.TextField(null=True, blank=True)
    duree_minutes = models.PositiveIntegerField()
    # Pourcentage minimal de bonnes réponses pour réussir (0-100).
    note_reussite = models.PositiveIntegerField()
    est_publie = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(
                fields=["certification", "titre"], name="unique_exam_title_per_certification"
            )
        ]

    def __str__(self):
        return self.titre


class Question(models.Model):
    exam = models.ForeignKey(
        MockExam, on_delete=models.CASCADE, related_name="questions"
    )
    texte = models.TextField()
    theme = models.CharField(max_length=100)
    explication = models.TextField(null=True, blank=True)
    position = models.PositiveIntegerField()

    class Meta:
        ordering = ["position", "id"]

    def __str__(self):
        return f"{self.exam_id} - Q{self.position}"


class Option(models.Model):
    question = models.ForeignKey(
        Question, on_delete=models.CASCADE, related_name="options"
    )
    texte = models.CharField(max_length=500)
    est_correcte = models.BooleanField(default=False)
    position = models.PositiveIntegerField()

    class Meta:
        ordering = ["position", "id"]

    def __str__(self):
        return self.texte


# ---------------------------------------------------------------------------
# Sprint 2 — passage et correction (US14)
# ---------------------------------------------------------------------------

STATUTS_TENTATIVE = [
    ("en_cours", "En cours"),
    ("reussi", "Réussi"),
    ("non_reussi", "Non réussi"),
]


class TentativeExamen(models.Model):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="tentatives"
    )
    examen = models.ForeignKey(
        MockExam, on_delete=models.CASCADE, related_name="tentatives"
    )
    date_debut = models.DateTimeField(auto_now_add=True)
    date_limite = models.DateTimeField()
    date_soumission = models.DateTimeField(null=True, blank=True)
    # Score en points (1 point par question) recalculé côté serveur.
    score = models.PositiveIntegerField(null=True, blank=True)
    score_max = models.PositiveIntegerField(null=True, blank=True)
    pourcentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    note_reussite = models.PositiveIntegerField()
    statut = models.CharField(max_length=20, choices=STATUTS_TENTATIVE, default="en_cours")
    duree_effective_secondes = models.PositiveIntegerField(null=True, blank=True)
    soumise_automatiquement = models.BooleanField(default=False)

    class Meta:
        ordering = ["-date_debut", "-id"]

    def __str__(self):
        return f"Tentative {self.pk} ({self.student_id} / {self.examen_id})"


class ReponseEtudiant(models.Model):
    tentative = models.ForeignKey(
        TentativeExamen, on_delete=models.CASCADE, related_name="reponses"
    )
    # SET_NULL : si l'administrateur modifie l'examen plus tard, la correction
    # reste lisible grâce à l'instantané ``correction``.
    question = models.ForeignKey(
        Question, on_delete=models.SET_NULL, null=True, related_name="reponses"
    )
    options_selectionnees = models.ManyToManyField(Option, blank=True, related_name="+")
    est_correcte = models.BooleanField(null=True, blank=True)
    points_obtenus = models.PositiveIntegerField(default=0)
    correction = models.JSONField(default=dict, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(
                fields=["tentative", "question"], name="unique_reponse_par_question"
            )
        ]
