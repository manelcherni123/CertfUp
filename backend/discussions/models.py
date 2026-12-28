"""Espace d'échange (F25) : un fil de discussion par certification.

Le rôle de l'auteur n'est pas recopié dans le message : il est lu sur le compte
(``User.role``), seule source de vérité.
"""

from django.conf import settings
from django.db import models

from catalog.models import Certification

LONGUEUR_MAX_MESSAGE = 2000


class Message(models.Model):
    certification = models.ForeignKey(
        Certification, on_delete=models.CASCADE, related_name="messages"
    )
    auteur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="messages_publies"
    )
    contenu = models.TextField(max_length=LONGUEUR_MAX_MESSAGE)
    reponse_a = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="reponses"
    )
    date_publication = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]
        indexes = [models.Index(fields=["certification", "id"], name="message_cert_id_idx")]

    def __str__(self):
        return f"Message {self.pk} - certification {self.certification_id}"