"""Règles métier des favoris (US06)."""

from catalog.models import Certification

from .models import Favori


class FavoriError(Exception):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def ajouter_favori(student, certification_id):
    try:
        certification = Certification.objects.get(pk=certification_id, est_active=True)
    except (Certification.DoesNotExist, ValueError, TypeError):
        raise FavoriError("Cette certification n'est pas disponible.", 400)
    favori, created = Favori.objects.get_or_create(student=student, certification=certification)
    return favori, created


def retirer_favori(student, certification_id):
    deleted, _ = Favori.objects.filter(student=student, certification_id=certification_id).delete()
    return deleted > 0
