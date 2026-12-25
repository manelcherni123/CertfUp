"""Règles métier du parcours de certification (Sprint 2)."""

from django.db import transaction
from django.utils import timezone

from catalog.models import Certification

from .models import ParcoursCertification


class ParcoursError(Exception):
    def __init__(self, message, status_code=400, code="invalid"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


def get_available_certification(certification_id):
    try:
        return Certification.objects.get(pk=certification_id, est_active=True)
    except (Certification.DoesNotExist, ValueError, TypeError):
        raise ParcoursError("Cette certification n'est pas disponible.", 400, "indisponible")


@transaction.atomic
def commencer_certification(student, certification, **params):
    """Adds the certification to the student's path (status « en cours »).

    - refuses a certification already started or obtained (409);
    - re-activates a previously abandoned one;
    - never touches the favourites.
    """
    if certification.statut_editeur == "retiree":
        raise ParcoursError(
            "Cette certification a été retirée par son éditeur : elle ne peut plus être commencée.",
            400, "retiree",
        )
    existing = ParcoursCertification.objects.select_for_update().filter(
        student=student, certification=certification
    ).first()
    if existing and existing.statut in ("en_cours", "obtenue"):
        label = "commencée" if existing.statut == "en_cours" else "obtenue"
        raise ParcoursError(
            f"Cette certification est déjà {label} dans votre parcours.", 409, "deja_dans_parcours"
        )
    fields = {
        "statut": "en_cours",
        "date_debut": params.get("date_debut") or timezone.localdate(),
        "date_obtention": None,
        "volume_horaire_estime": params.get("volume_horaire_estime"),
        "duree_seance_minutes": params.get("duree_seance_minutes"),
        "date_objectif": params.get("date_objectif"),
    }
    if existing:
        for key, value in fields.items():
            setattr(existing, key, value)
        existing.save()
        return existing, False
    return ParcoursCertification.objects.create(
        student=student, certification=certification, **fields
    ), True


def changer_statut(item, statut):
    item.statut = statut
    if statut == "obtenue":
        item.date_obtention = item.date_obtention or timezone.localdate()
    else:
        item.date_obtention = None
    item.save()
    return item
