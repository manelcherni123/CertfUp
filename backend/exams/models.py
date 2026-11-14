from django.conf import settings
from django.db import models

from catalog.models import Certification


class MockExam(models.Model):
    certification = models.OneToOneField(
        Certification, on_delete=models.CASCADE, related_name="mock_exam"
    )
    titre = models.CharField(max_length=200)
    duree_minutes = models.PositiveIntegerField()
    note_reussite = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]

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


class ExamAttempt(models.Model):
    """A student's attempt at a mock exam (US14).

    The score is always computed server-side from the stored options; nothing
    coming from the client is trusted. An attempt starts ``en_cours`` and is
    frozen (``termine``) on submission, after which it can no longer be edited.
    """

    STATUTS = [
        ("en_cours", "En cours"),
        ("termine", "Terminé"),
    ]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="exam_attempts",
    )
    exam = models.ForeignKey(
        MockExam, on_delete=models.CASCADE, related_name="attempts"
    )
    statut = models.CharField(max_length=20, choices=STATUTS, default="en_cours")

    nb_questions = models.PositiveIntegerField(default=0)
    nb_correctes = models.PositiveIntegerField(default=0)
    # Percentage (0-100) computed on the server, null while the attempt is open.
    score = models.PositiveIntegerField(null=True, blank=True)
    reussi = models.BooleanField(null=True, blank=True)

    started_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-started_at", "id"]
        indexes = [
            models.Index(fields=["student", "statut"]),
            models.Index(fields=["exam", "student"]),
        ]

    def __str__(self):
        return f"Tentative {self.pk} - {self.student_id} / examen {self.exam_id}"


class AttemptAnswer(models.Model):
    """One submitted answer of an ``ExamAttempt`` (US14)."""

    attempt = models.ForeignKey(
        ExamAttempt, on_delete=models.CASCADE, related_name="answers"
    )
    question = models.ForeignKey(
        Question, on_delete=models.CASCADE, related_name="attempt_answers"
    )
    # Null when the student left the question unanswered.
    selected_option = models.ForeignKey(
        Option,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )
    est_correcte = models.BooleanField(default=False)

    class Meta:
        ordering = ["question__position", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["attempt", "question"],
                name="unique_answer_per_attempt_question",
            )
        ]

    def __str__(self):
        return f"Tentative {self.attempt_id} - Q{self.question_id}"
