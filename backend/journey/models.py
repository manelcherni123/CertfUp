from django.conf import settings
from django.db import models

from catalog.models import Certification

STATUTS = [
    ("en_cours", "En cours"),
    ("obtenue", "Obtenue"),
    ("abandonnee", "Abandonnée"),
]

# Statuses of an official certification exam request (US15 / US16).
STATUTS_DEMANDE = [
    ("en_attente", "En attente"),
    ("acceptee", "Acceptée"),
    ("refusee", "Refusée"),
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


class ExamRequest(models.Model):
    """Official certification exam request submitted by a student (US15/US16).

    This is *not* a mock exam attempt (US14): it is a request for the real
    certification exam, reviewed by an administrator who sets the status.
    """

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="exam_requests",
    )
    certification = models.ForeignKey(
        Certification, on_delete=models.CASCADE, related_name="exam_requests"
    )
    statut = models.CharField(
        max_length=20, choices=STATUTS_DEMANDE, default="en_attente"
    )
    # Optional motivation provided by the student.
    message = models.TextField(null=True, blank=True)
    # Reason set by the administrator when accepting / refusing.
    motif_decision = models.TextField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    decide_le = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "id"]
        indexes = [
            models.Index(fields=["student", "statut"]),
            models.Index(fields=["certification", "statut"]),
        ]
        constraints = [
            # At most one *pending* request per student and certification.
            # A student may re-apply once a previous request was decided.
            models.UniqueConstraint(
                fields=["student", "certification"],
                condition=models.Q(statut="en_attente"),
                name="unique_pending_exam_request",
            )
        ]

    def __str__(self):
        return (
            f"Demande {self.pk} - {self.student_id} / "
            f"{self.certification_id} ({self.statut})"
        )
