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
