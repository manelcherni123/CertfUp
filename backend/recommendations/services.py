"""Calcul, stockage et rafraîchissement des recommandations (US08)."""

import hashlib
import json

from django.db import transaction
from django.db.models import Count, Max
from django.utils import timezone

from ai_engine import recommender
from ai_engine.data_preparation import (
    REQUIRED_PROFILE_FIELDS,
    prepare_certifications,
    prepare_student,
)
from catalog.models import Certification

from .models import Recommandation


def candidate_queryset():
    return Certification.objects.filter(est_active=True).exclude(statut_editeur="retiree")


def input_signature(user):
    """Hash of everything the engine reads: recomputation happens when it changes."""
    catalog = candidate_queryset().aggregate(n=Count("id"), last=Max("updated_at"))
    payload = {
        "profil": [user.niveau_etude, user.filiere, user.centres_interet, user.objectifs_carriere,
                   user.competences],
        "favoris": sorted(user.favoris.values_list("certification_id", flat=True)),
        "parcours": sorted(user.parcours.values_list("certification_id", "statut")),
        "catalogue": [catalog["n"], catalog["last"].isoformat() if catalog["last"] else None],
        "version": recommender.MODEL_VERSION,
    }
    return hashlib.sha256(json.dumps(payload, default=str).encode()).hexdigest()


def profile_status(user):
    student = prepare_student(user)
    missing = [{"champ": key, "label": REQUIRED_PROFILE_FIELDS[key]} for key in student.missing]
    # Without interests AND objectives there is nothing meaningful to compare.
    blocking = "centres_interet" in student.missing and "objectifs_carriere" in student.missing
    return student, missing, blocking


@transaction.atomic
def compute_recommendations(user):
    student, missing, blocking = profile_status(user)
    signature = input_signature(user)
    Recommandation.objects.filter(student=user).delete()
    if blocking:
        return {"statut": "profil_incomplet", "manquants": missing, "signature": signature}
    certs = prepare_certifications(candidate_queryset())
    results = recommender.recommend(student, certs)
    now = timezone.now()
    Recommandation.objects.bulk_create([
        Recommandation(
            student=user, certification_id=r.certification_id, rang=rank, score=r.score,
            explication=r.explication,
            details={
                "composantes": r.composantes,
                "poids": recommender.WEIGHTS,
                "raisons": r.raisons,
                "mots_cles": r.mots_cles,
                "competences_correspondantes": r.competences_correspondantes,
                "niveau_utilise": r.niveau_utilise,
                "niveau_estime": r.niveau_estime,
                "est_favori": r.certification_id in student.favoris,
            },
            date_generation=now, version_modele=recommender.MODEL_VERSION,
            signature_entrees=signature,
        )
        for rank, r in enumerate(results, start=1)
    ])
    return {"statut": "ok" if results else "aucun_resultat", "manquants": missing,
            "signature": signature}


def get_or_refresh(user, force=False):
    """Returns stored recommendations, recomputing them if inputs changed."""
    signature = input_signature(user)
    stored = Recommandation.objects.filter(student=user)
    first = stored.first()
    recomputed = False
    if force or first is None or first.signature_entrees != signature:
        _student, missing, blocking = profile_status(user)
        if force or first is not None or not blocking:
            info = compute_recommendations(user)
            recomputed = True
        else:
            info = {"statut": "profil_incomplet", "manquants": missing}
    else:
        _student, missing, _blocking = profile_status(user)
        info = {"statut": "ok", "manquants": missing}
    stored = Recommandation.objects.filter(student=user).select_related("certification")
    if info["statut"] == "ok" and not stored.exists():
        info["statut"] = "aucun_resultat"
    return stored, info, recomputed
