"""Statistiques réelles du tableau de bord et mise en cache de l'encouragement (US19, US26)."""

import hashlib
import json
from datetime import date, datetime, time, timedelta

from django.db import transaction
from django.utils import timezone

from ai_engine.encouragement import generer_message
from exam_requests.models import STATUTS_DEMANDE, STATUTS_OUVERTS, DemandeExamen
from exams.models import TentativeExamen
from journey.models import STATUTS as STATUTS_PARCOURS, ParcoursCertification
from revision_plans.models import TacheRevision

from .models import MessageEncouragement


def _datetime(value):
    if value is None:
        return None
    if isinstance(value, datetime):
        return value if timezone.is_aware(value) else timezone.make_aware(value)
    if isinstance(value, date):
        return timezone.make_aware(datetime.combine(value, time.min))
    if isinstance(value, str):
        try:
            return _datetime(datetime.fromisoformat(value))
        except ValueError:
            return None
    return None


def _iso(value):
    dt = _datetime(value)
    return dt.isoformat() if dt else None


def calculer_statistiques(user):
    """Toutes les statistiques proviennent uniquement des données de l'étudiant."""
    parcours = list(
        ParcoursCertification.objects.filter(student=user)
        .select_related("certification")
    )
    total = len(parcours)
    obtenues = [p for p in parcours if p.statut == "obtenue"]
    en_cours = [p for p in parcours if p.statut == "en_cours"]
    abandonnees = [p for p in parcours if p.statut == "abandonnee"]
    completion = round(len(obtenues) / total * 100) if total else 0
    repartition = []
    for code, label in STATUTS_PARCOURS:
        count = sum(1 for p in parcours if p.statut == code)
        repartition.append({
            "statut": code,
            "label": label,
            "count": count,
            "pourcentage": round(count / total * 100) if total else 0,
        })

    tentatives = list(
        TentativeExamen.objects.filter(student=user)
        .exclude(statut="en_cours")
        .select_related("examen", "examen__certification")
    )
    pourcentages = [float(t.pourcentage) for t in tentatives if t.pourcentage is not None]
    moyenne = round(sum(pourcentages) / len(pourcentages), 1) if pourcentages else None
    meilleur = round(max(pourcentages), 1) if pourcentages else None
    reussites = sum(1 for t in tentatives if t.statut == "reussi")
    demandes_ouvertes = DemandeExamen.objects.filter(
        student=user, statut__in=STATUTS_OUVERTS
    ).count()

    taches = TacheRevision.objects.filter(seance__planning__student=user)
    taches_terminees = taches.filter(statut="terminee").count()
    taches_en_retard = (
        taches.exclude(statut="terminee")
        .filter(seance__planning__statut="actif", date_prevue__lt=timezone.localdate())
        .count()
    )

    activites = _activites_recentes(user, parcours, tentatives)
    activite_recente = activites[0]["date"] if activites else None
    jours_inactivite = None
    if activite_recente:
        jours_inactivite = max(0, (timezone.now() - _datetime(activite_recente)).days)

    derniere_obtention = None
    obtention_max = max((_datetime(p.date_obtention) for p in obtenues if p.date_obtention),
                        default=None)
    if obtention_max:
        derniere_obtention = {
            "certification": next(
                p.certification.nom for p in obtenues
                if _datetime(p.date_obtention) == obtention_max
            ),
            "date": obtention_max.date().isoformat(),
        }
    dernier_examen = None
    if tentatives:
        latest = max(tentatives, key=lambda t: (_datetime(t.date_soumission) or _datetime(t.date_debut)))
        dernier_examen = {
            "titre": latest.examen.titre,
            "pourcentage": float(latest.pourcentage) if latest.pourcentage is not None else None,
            "statut": latest.statut,
            "date": _iso(latest.date_soumission or latest.date_debut),
        }

    stats = {
        "certifications": {
            "total": total,
            "obtenues": len(obtenues),
            "en_cours": len(en_cours),
            "abandonnees": len(abandonnees),
            "restantes": total - len(obtenues),
            "pourcentage_completion": completion,
            "repartition": repartition,
            "en_cours_details": [
                {
                    "id": p.id,
                    "certification_id": p.certification_id,
                    "code": p.certification.code,
                    "nom": p.certification.nom,
                    "fournisseur": p.certification.fournisseur,
                    "date_debut": p.date_debut.isoformat() if p.date_debut else None,
                    "date_objectif": p.date_objectif.isoformat() if p.date_objectif else None,
                }
                for p in en_cours[:6]
            ],
            "obtenues_details": [
                {
                    "id": p.id,
                    "certification_id": p.certification_id,
                    "code": p.certification.code,
                    "nom": p.certification.nom,
                    "fournisseur": p.certification.fournisseur,
                    "date_obtention": p.date_obtention.isoformat() if p.date_obtention else None,
                }
                for p in sorted(obtenues, key=lambda p: p.date_obtention or date.min, reverse=True)[:6]
            ],
        },
        "examens": {
            "tentatives_terminees": len(tentatives),
            "moyenne_pourcentage": moyenne,
            "meilleur_pourcentage": meilleur,
            "reussites": reussites,
            "tentatives_en_cours": TentativeExamen.objects.filter(
                student=user, statut="en_cours"
            ).count(),
            "demandes_en_attente": demandes_ouvertes,
            "note_reussite_examens": sorted({t.note_reussite for t in tentatives}),
        },
        "revision": {
            "taches_terminees": taches_terminees,
            "taches_en_retard": taches_en_retard,
        },
        "activites_recentes": activites,
        "derniere_obtention": derniere_obtention,
        "dernier_examen": dernier_examen,
        "jours_depuis_activite": jours_inactivite,
        "student": {
            "first_name": user.first_name,
            "last_name": user.last_name,
            "full_name": user.full_name,
        },
        "date": timezone.localdate().isoformat(),
    }
    return stats


def _activites_recentes(user, parcours, tentatives):
    events = []
    for p in parcours:
        nom = f"{p.certification.nom} ({p.certification.code})"
        if p.statut == "obtenue" and p.date_obtention:
            events.append(("certification_obtenue", "workspace_premium",
                           "Certification obtenue", nom, _datetime(p.date_obtention), "/parcours"))
        elif p.statut == "abandonnee":
            events.append(("parcours_abandonne", "pause_circle",
                           "Parcours abandonné", nom, _datetime(p.updated_at), "/parcours"))
        events.append(("parcours_commence", "route", "Parcours démarré",
                       nom, _datetime(p.created_at), "/parcours"))

    for t in tentatives:
        pct = f" — {float(t.pourcentage):g} %" if t.pourcentage is not None else ""
        events.append(("examen_termine", "quiz", f"Examen blanc terminé{pct}",
                       f"{t.examen.titre} ({t.get_statut_display()})",
                       _datetime(t.date_soumission or t.date_debut),
                       f"/examens/tentatives/{t.id}"))

    demandes = DemandeExamen.objects.filter(student=user).select_related("certification")
    for d in demandes:
        label = dict(STATUTS_DEMANDE).get(d.statut, d.statut)
        events.append(("demande_statut", "outgoing_mail",
                       f"Demande {d.reference or d.pk} — {label}",
                       d.certification.nom, _datetime(d.date_mise_a_jour), "/demandes"))

    events = [e for e in events if e[4] is not None]
    events.sort(key=lambda e: e[4], reverse=True)
    return [
        {
            "type": kind,
            "icon": icon,
            "titre": titre,
            "description": description,
            "date": dt.isoformat(),
            "link": link,
        }
        for kind, icon, titre, description, dt, link in events[:10]
    ]


def signature_progression(stats):
    """Hash des données qui doivent déclencher un nouveau message d'encouragement."""
    certs = stats["certifications"]
    exams = stats["examens"]
    payload = {
        "total": certs["total"],
        "obtenues": certs["obtenues"],
        "en_cours": certs["en_cours"],
        "abandonnees": certs["abandonnees"],
        "completion": certs["pourcentage_completion"],
        "obtention": stats["derniere_obtention"],
        "examens_termines": exams["tentatives_terminees"],
        "moyenne": exams["moyenne_pourcentage"],
        "reussites": exams["reussites"],
        "dernier_examen": stats["dernier_examen"],
        "taches_terminees": stats["revision"]["taches_terminees"],
        "taches_en_retard": stats["revision"]["taches_en_retard"] > 0,
        "inactivite": (stats["jours_depuis_activite"] or 0) >= 14,
        "version": 1,
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()


def _serialiser_encouragement(row, regenerated=False):
    return {
        "titre": row.titre,
        "message": row.message,
        "source": row.source,
        "source_label": row.get_source_display(),
        "date_generation": row.date_generation.isoformat(),
        "regenerated": regenerated,
    }


@transaction.atomic
def obtenir_encouragement(user, force=False):
    """Réutilise le message mis en cache tant que la progression n'a pas changé."""
    stats = calculer_statistiques(user)
    signature = signature_progression(stats)
    row = MessageEncouragement.objects.select_for_update().filter(student=user).first()

    if row and not force and row.signature == signature:
        if timezone.now() - row.date_generation < timedelta(days=7):
            return _serialiser_encouragement(row), False

    titre, message, source = generer_message(stats, variation=row.regenerations if row else 0)
    if row is None:
        row = MessageEncouragement(student=user)
    elif force:
        row.regenerations += 1
    row.titre = titre
    row.message = message
    row.source = source
    row.signature = signature
    row.save()
    return _serialiser_encouragement(row, regenerated=force), True
