from django.db import models


class FAQ(models.Model):
    """Informations officielles (TEK-UP, bourse, démarches) saisies par l'administration."""

    question = models.CharField(max_length=255)
    reponse = models.TextField()
    est_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["id"]
        verbose_name = "question fréquente"
        verbose_name_plural = "questions fréquentes"

    def __str__(self):
        return self.question
