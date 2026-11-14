from django.conf import settings
from django.db import models

from catalog.models import Certification


class RevisionTask(models.Model):
    """A single revision task of a student's AI-generated planning.

    Integration contract between US12 (AI planning) and US13 (task tracking):

    * US12 is responsible for *creating* ``RevisionTask`` rows (one per revision
      step). It must fill ``student``, ``titre``, ``date_prevue`` and, when
      known, ``certification``, ``description``, ``duree_estimee_minutes`` and
      ``position``. The planning order within a day is given by ``position``.
    * US13 only ever *reads* those rows and toggles ``est_terminee``
      (and ``terminee_le``). It never creates, deletes or reschedules a task.

    Keeping the model here (rather than in ``journey``) lets the AI planner own
    the planning while the student-facing API stays a thin, read-and-toggle
    layer.
    """

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="revision_tasks",
    )
    certification = models.ForeignKey(
        Certification,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="revision_tasks",
    )
    titre = models.CharField(max_length=200)
    description = models.TextField(null=True, blank=True)
    date_prevue = models.DateField()
    duree_estimee_minutes = models.PositiveIntegerField(null=True, blank=True)
    est_terminee = models.BooleanField(default=False)
    terminee_le = models.DateTimeField(null=True, blank=True)
    position = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["date_prevue", "position", "id"]
        indexes = [
            models.Index(fields=["student", "date_prevue"]),
            models.Index(fields=["student", "est_terminee"]),
        ]

    def __str__(self):
        return f"{self.student_id} - {self.titre} ({self.date_prevue})"
