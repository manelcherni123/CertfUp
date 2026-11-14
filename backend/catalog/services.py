"""Services métier du catalogue : annotations par utilisateur et import TEK-UP."""

import json
from datetime import date
from decimal import Decimal
from pathlib import Path

from django.db import transaction
from django.db.models import Count, Exists, OuterRef, Q, Subquery

from .models import Certification, Chapitre, ModuleFormation, RessourcePedagogique

DATA_FILE = Path(__file__).resolve().parent / "data" / "tekup_catalog.json"


def annotate_for_user(qs, user):
    """Adds per-user flags so list views stay at a constant number of queries."""
    from exams.models import MockExam
    from favorites.models import Favori
    from journey.models import ParcoursCertification

    is_student = bool(user and user.is_authenticated and user.role == "student")
    exams = MockExam.objects.filter(certification=OuterRef("pk"))
    if is_student:
        exams = exams.filter(est_publie=True)
    qs = qs.annotate(
        nb_examens_blancs=Subquery(
            exams.order_by().values("certification").annotate(n=Count("id")).values("n")[:1]
        ),
        nb_modules=Count("modules", distinct=True),
    )
    if is_student:
        qs = qs.annotate(
            est_favori=Exists(Favori.objects.filter(student=user, certification=OuterRef("pk"))),
            statut_parcours=Subquery(
                ParcoursCertification.objects.filter(
                    student=user, certification=OuterRef("pk")
                ).values("statut")[:1]
            ),
        )
    return qs


def fix_null_counts(instance):
    if getattr(instance, "nb_examens_blancs", 0) is None:
        instance.nb_examens_blancs = 0
    return instance


# ---------------------------------------------------------------------------
# Import idempotent du catalogue officiel TEK-UP
# ---------------------------------------------------------------------------

DETAIL_FIELDS = [
    "description", "public_cible", "niveau", "niveau_officiel", "duree_examen_minutes",
    "nombre_questions", "format_examen", "note_reussite", "langue_examen",
    "valeur_indicative", "devise", "statut_editeur",
]
LIST_DETAIL_FIELDS = ["objectifs", "competences", "prerequis", "debouches"]

# Fields filled by the legacy Sprint 1 seed with values that do not come from an
# official source. When a legacy row is matched by the import, these values are
# cleared unless the administrator has explicitly edited them.
UNVERIFIED_LEGACY_FIELDS = [
    "description", "competences", "prerequis", "debouches", "duree_preparation_heures",
    "duree_examen_minutes", "valeur_indicative", "devise", "incluse_bourse", "niveau",
]


def load_catalog_file(path=None):
    path = Path(path) if path else DATA_FILE
    return json.loads(path.read_text(encoding="utf-8"))


def _find_existing(item):
    codes = [item["ref"], *(item.get("legacy_codes") or [])]
    for code in codes:
        cert = Certification.objects.filter(code__iexact=code).first()
        if cert:
            return cert
    return None


@transaction.atomic
def import_tekup_catalog(data=None, deactivate_missing=True):
    """Creates or updates certifications from the frozen TEK-UP data file.

    Idempotent: running it twice produces the same database state.
    Fields edited by an administrator (provenance == "admin") are never
    overwritten. Returns a report dict.
    """
    data = data or load_catalog_file()
    meta = data["meta"]
    consulted = date.fromisoformat(meta["date_consultation"])
    details = data.get("details", {})
    report = {"crees": 0, "mis_a_jour": 0, "fiches_detaillees": 0, "hors_catalogue": 0,
              "modules": 0, "chapitres": 0, "ressources": 0}
    seen_ids = []

    for item in data["certifications"]:
        cert = _find_existing(item)
        created = cert is None
        if created:
            cert = Certification(code=item["ref"])
        provenance = dict(cert.provenance or {})

        def put(field, value, origin="officiel"):
            if provenance.get(field) == "admin":
                return
            setattr(cert, field, value)
            if value in (None, "", []):
                provenance.pop(field, None)
            else:
                provenance[field] = origin

        if not created and cert.statut_verification in ("non_verifie",):
            for field in UNVERIFIED_LEGACY_FIELDS:
                if provenance.get(field) != "admin":
                    setattr(cert, field, None)
                    provenance.pop(field, None)

        cert.code = item["ref"]
        put("nom", item["nom"])
        put("libelle_tekup", item.get("libelle_tekup"))
        put("fournisseur", item["fournisseur"])
        put("domaine", item["domaine"])
        put("sous_domaine", item.get("sous_domaine"))
        put("categorie_tekup", item.get("categorie_tekup"))
        put("code_examen", item.get("code_examen"))
        put("source_url", item.get("source_url"))
        put("provider_url", item.get("provider_url"))
        cert.source_catalogue = item.get("source_catalogue") or meta["source_catalogue"]
        cert.date_consultation_source = consulted
        notes = [n for n in [item.get("note")] if n]
        if item.get("description") and provenance.get("description") != "admin":
            cert.description = item["description"]
            provenance["description"] = "officiel"

        detail = details.get(item.get("detail") or "")
        if detail:
            for field in DETAIL_FIELDS:
                if field in detail:
                    value = detail[field]
                    if field == "valeur_indicative" and value is not None:
                        value = Decimal(value)
                    put(field, value)
            for field in LIST_DETAIL_FIELDS:
                if field in detail:
                    put(field, "\n".join(detail[field]))
            if "modalites" in detail:
                put("modalites_examen", detail["modalites"])
            cert.sources_complementaires = detail.get("sources", [])
            notes.append(detail.get("note_source"))
            cert.statut_verification = "verifie"
            report["fiches_detaillees"] += 1
        elif cert.statut_verification not in ("admin",):
            cert.statut_verification = "partiel"

        cert.note_source = " ".join(n for n in notes if n) or None
        cert.provenance = provenance
        if created:
            cert.est_active = True
        if cert.statut_verification == "hors_catalogue":
            cert.statut_verification = "partiel"
        cert.save()
        seen_ids.append(cert.id)
        report["crees" if created else "mis_a_jour"] += 1

        if detail:
            counts = _sync_programme(cert, detail)
            for key in ("modules", "chapitres", "ressources"):
                report[key] += counts[key]
        for res in item.get("ressources", []):
            _, made = RessourcePedagogique.objects.update_or_create(
                certification=cert, url=res["url"], module=None, chapitre=None,
                defaults={"titre": res["titre"], "type_ressource": res["type_ressource"],
                          "source": res.get("source"), "ordre": 1},
            )
            report["ressources"] += int(made)
        _ensure_official_link(cert)

    if deactivate_missing:
        # Rows that are not part of the official TEK-UP catalogue (e.g. legacy
        # Sprint 1 demo rows) are kept for history but hidden from students.
        missing = Certification.objects.exclude(id__in=seen_ids).exclude(
            statut_verification="admin"
        )
        report["hors_catalogue"] = missing.update(
            est_active=False, statut_verification="hors_catalogue"
        )
    report["total_catalogue"] = len(seen_ids)
    return report


def _ensure_official_link(cert):
    if not cert.source_url:
        return
    RessourcePedagogique.objects.get_or_create(
        certification=cert, url=cert.source_url, module=None, chapitre=None,
        defaults={
            "titre": "Page officielle de la certification",
            "type_ressource": "lien",
            "source": cert.fournisseur,
            "ordre": 0,
        },
    )


def _sync_programme(cert, detail):
    """Synchronises official modules (exam domains) and chapters.

    Only modules whose ``source`` is "officiel" are managed here; modules added
    by an administrator are left untouched.
    """
    counts = {"modules": 0, "chapitres": 0, "ressources": 0}
    source_url = (detail.get("sources") or [None])[0]
    wanted_titles = []
    for index, module_data in enumerate(detail["modules"], start=1):
        wanted_titles.append(module_data["titre"])
        module, created = ModuleFormation.objects.get_or_create(
            certification=cert, titre=module_data["titre"], source="officiel",
            defaults={"ordre": index},
        )
        counts["modules"] += int(created)
        module.poids_examen = module_data.get("poids_examen")
        module.description = module_data.get("description") or (
            f"Domaine officiel de l'examen"
            + (f" — pondération {module_data['poids_examen']}." if module_data.get("poids_examen") else ".")
        )
        module.source_url = source_url
        if created:
            module.ordre = index
        module.save()
        chapter_titles = []
        for c_index, chapter_data in enumerate(module_data["chapitres"], start=1):
            chapter_titles.append(chapter_data["titre"])
            chapter, c_created = Chapitre.objects.get_or_create(
                module=module, titre=chapter_data["titre"], defaults={"ordre": c_index}
            )
            counts["chapitres"] += int(c_created)
            points = chapter_data.get("points") or []
            chapter.contenu = "\n".join(points) or None
            chapter.description = "Objectif officiel de l'examen."
            chapter.save()
        # Official chapters removed upstream are removed here too.
        module.chapitres.exclude(titre__in=chapter_titles).delete()
    ModuleFormation.objects.filter(certification=cert, source="officiel").exclude(
        titre__in=wanted_titles
    ).delete()
    for res in detail.get("ressources", []):
        _, made = RessourcePedagogique.objects.update_or_create(
            certification=cert, url=res["url"], titre=res["titre"],
            defaults={"type_ressource": res["type_ressource"], "source": res.get("source"),
                      "ordre": 2},
        )
        counts["ressources"] += int(made)
    for src in detail.get("sources", []):
        _, made = RessourcePedagogique.objects.get_or_create(
            certification=cert, url=src, module=None, chapitre=None,
            defaults={"titre": "Guide / programme officiel de l'examen",
                      "type_ressource": "document", "source": cert.fournisseur, "ordre": 1},
        )
        counts["ressources"] += int(made)
    return counts


def search_q(term):
    return (
        Q(nom__icontains=term) | Q(code__icontains=term) | Q(code_examen__icontains=term)
        | Q(fournisseur__icontains=term) | Q(sous_domaine__icontains=term)
        | Q(libelle_tekup__icontains=term)
    )
