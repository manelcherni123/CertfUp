"""Orchestration base de données du planning (US10–US13).

La logique de planification elle-même vit dans ``ai_engine.planner`` ; ce
module récupère les données (certification, programme, disponibilités, tâches
déjà réalisées), appelle le moteur, vérifie et enregistre le résultat de façon
transactionnelle.
"""

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from ai_engine import planner
from exams.models import MockExam

from .models import Disponibilite, PlanningRevision, SeanceRevision, TacheRevision


class PlanningError(Exception):
    def __init__(self, message, status_code=400, code="invalid", champs=None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.champs = champs or []

    def as_response(self):
        return {"detail": self.message, "code": self.code, "champs": self.champs}


# ---------------------------------------------------------------------------
# Disponibilités
# ---------------------------------------------------------------------------


@transaction.atomic
def enregistrer_disponibilites(parcours, items):
    """Replaces the availability set of a started certification."""
    wanted = {item["jour_semaine"]: item["duree_disponible_minutes"] for item in items}
    parcours.disponibilites.exclude(jour_semaine__in=wanted.keys()).delete()
    for day, minutes in wanted.items():
        Disponibilite.objects.update_or_create(
            parcours_certification=parcours, jour_semaine=day,
            defaults={"student": parcours.student, "duree_disponible_minutes": minutes},
        )
    return list(parcours.disponibilites.all())


def availability_map(parcours):
    return {d.jour_semaine: d.duree_disponible_minutes for d in parcours.disponibilites.all()}


# ---------------------------------------------------------------------------
# Données d'entrée du moteur
# ---------------------------------------------------------------------------


def programme_inputs(certification):
    modules = []
    for module in certification.modules.prefetch_related("chapitres").order_by("ordre", "id"):
        chapters = []
        for chapter in module.chapitres.all().order_by("ordre", "id"):
            points = [p.strip() for p in (chapter.contenu or "").splitlines() if p.strip()]
            chapters.append(planner.ChapterInput(
                id=chapter.id, titre=chapter.titre, duree_minutes=chapter.duree_estimee_minutes,
                nb_points=len(points), points=points,
            ))
        modules.append(planner.ModuleInput(
            id=module.id, titre=module.titre, poids_examen=module.poids_examen,
            duree_minutes=module.duree_estimee_minutes, chapitres=chapters,
        ))
    return modules


def exam_inputs(certification):
    exams = MockExam.objects.filter(certification=certification, est_publie=True)
    return [planner.ExamInput(id=e.id, titre=e.titre, duree_minutes=e.duree_minutes)
            for e in exams if e.questions.exists()][:1]


def volume_for(parcours):
    """Returns (minutes, source). Fallback niveau si aucune durée officielle."""
    cert = parcours.certification
    if cert.duree_preparation_heures:
        return cert.duree_preparation_heures * 60, "certification"
    if getattr(parcours, "volume_horaire_estime", None):
        return parcours.volume_horaire_estime * 60, "etudiant"
    try:
        from catalog.plan_extractor import default_heures_preparation
        return default_heures_preparation(cert) * 60, "estimation_niveau"
    except Exception:
        return None, None


def done_minutes_by_unit(parcours):
    rows = (
        TacheRevision.objects.filter(seance__planning__parcours_certification=parcours,
                                     statut="terminee")
        .values("unite_cle").annotate(total=Sum("duree_estimee"))
    )
    return {row["unite_cle"]: row["total"] for row in rows}


# ---------------------------------------------------------------------------
# Génération / adaptation
# ---------------------------------------------------------------------------


def active_planning(parcours):
    return parcours.plannings.filter(statut="actif").order_by("-version").first()


@transaction.atomic
def generer_planning(parcours, motif="generation", date_debut=None, confirmer=False):
    """Builds a new plan version for a started certification.

    Completed tasks of previous versions are kept (history) and their minutes
    are deducted from the work to schedule. Requires ``confirmer`` when an
    active plan would be replaced.
    """
    if parcours.statut != "en_cours":
        raise PlanningError("Le planning n'est disponible que pour une certification en cours.",
                            400, "parcours_inactif")
    current = active_planning(parcours)
    if current and not confirmer:
        raise PlanningError(
            "Un planning existe déjà pour cette certification. Confirmez pour le remplacer "
            "(les tâches terminées sont conservées).", 409, "confirmation_requise",
        )
    availability = availability_map(parcours)
    if not availability:
        raise PlanningError("Renseignez vos disponibilités avant de générer le planning.",
                            400, "disponibilites_absentes", ["disponibilites"])
    cert = parcours.certification
    try:
        from catalog.plan_extractor import ensure_plan_for_certification
        if not cert.modules.exists():
            ensure_plan_for_certification(cert)
        elif cert.modules.filter(source__in=("officiel", "extraction")).count() < 2:
            # Peu de modules structurés : tenter une extraction si guide dispo
            ensure_plan_for_certification(cert)
    except Exception as exc:
        import logging
        logging.getLogger(__name__).warning("ensure_plan: %s", exc)
    modules = programme_inputs(cert)
    exams = exam_inputs(cert)
    volume, volume_source = volume_for(parcours)
    try:
        units, source = planner.build_units(modules, volume, exams)
    except planner.PlanningDataError as exc:
        raise PlanningError(exc.message, 400, exc.code, exc.champs)
    source_volume = "programme" if source == "programme" else ("etudiant" if volume_source == "estimation_niveau" else volume_source)
    total_minutes = sum(u.minutes for u in units)

    done = done_minutes_by_unit(parcours)
    to_plan = planner.remaining_units(units, done)
    today = timezone.localdate()
    start = date_debut or max(parcours.date_debut, today)
    if current and motif != "generation":
        start = max(start, today)
    warnings = []
    if not to_plan:
        raise PlanningError("Toutes les tâches de ce programme sont déjà terminées.",
                            400, "deja_termine")
    try:
        sessions, end = planner.schedule(to_plan, availability, start, parcours.duree_seance_minutes)
    except planner.PlanningDataError as exc:
        raise PlanningError(exc.message, 400, exc.code, exc.champs)
    warning = planner.target_warning(end, parcours.date_objectif, sum(u.minutes for u in to_plan),
                                     availability, start)
    if warning:
        warnings.append(warning)
    if source_volume == "etudiant":
        warnings.append(
            "Le volume horaire utilisé est une estimation que vous avez fournie : la fiche "
            "officielle ne publie pas de durée de préparation."
        )
    if source == "volume":
        warnings.append(
            "Les durées par chapitre sont calculées à partir du volume total et de la "
            "pondération officielle de l'examen (les durées pédagogiques ne sont pas publiées)."
        )

    previous_open = {}
    version = 1
    if current:
        version = current.version + 1
        for task in TacheRevision.objects.filter(seance__planning=current).exclude(statut="terminee"):
            previous_open.setdefault(task.unite_cle, task)
        current.statut = "archive"
        current.save(update_fields=["statut", "updated_at"])
    else:
        last = parcours.plannings.order_by("-version").first()
        version = (last.version + 1) if last else 1

    plan = PlanningRevision.objects.create(
        student=parcours.student, parcours_certification=parcours, date_debut=start,
        date_fin_estimee=end, version=version, volume_total_minutes=total_minutes,
        source_volume=source_volume, motif=motif, avertissements=warnings,
        parametres={
            "disponibilites": {str(k): v for k, v in sorted(availability.items())},
            "duree_seance_minutes": parcours.duree_seance_minutes or planner.DEFAULT_SESSION,
            "volume_minutes": volume,
            "minutes_deja_terminees": sum(done.values()),
            "date_objectif": parcours.date_objectif.isoformat() if parcours.date_objectif else None,
            "regles": {"revision_ratio": planner.REVISION_RATIO, "min_chunk": planner.MIN_CHUNK},
        },
    )
    order = 0
    for session in sessions:
        modules_in = []
        for task in session.taches:
            if task.unit.module_titre and task.unit.module_titre not in modules_in:
                modules_in.append(task.unit.module_titre)
        seance = SeanceRevision.objects.create(
            planning=plan, date=session.date, titre=planner.session_title(session),
            description=("Au programme : " + ", ".join(modules_in) + ".") if modules_in else None,
            duree_estimee=session.minutes, ordre=session.ordre,
        )
        for task in session.taches:
            order += 1
            TacheRevision.objects.create(
                seance=seance, certification=cert, module_id=task.unit.module_id,
                chapitre_id=task.unit.chapitre_id, titre=task.titre,
                description=task.unit.description, type_tache=task.unit.type_tache,
                unite_cle=task.unit.cle, date_prevue=session.date, duree_estimee=task.minutes,
                ordre=order, reportee_de=previous_open.get(task.unit.cle),
            )

    # Provenance visible pour l'étudiant
    try:
        first_mod = cert.modules.filter(source__in=("officiel", "extraction")).first()
        confiance = getattr(first_mod, "niveau_confiance", None) if first_mod else None
        if not confiance:
            confiance = "estimee" if cert.modules.exists() else "estimee"
        editeur = cert.fournisseur or ""
        if confiance == "officielle":
            badge = f"Plan basé sur le guide officiel de {editeur}".strip()
        else:
            badge = "Plan estimé à partir des compétences de la certification"
        params = dict(plan.parametres or {})
        params["provenance"] = confiance
        params["badge_plan"] = badge
        if first_mod and getattr(first_mod, "version_guide", None):
            params["version_guide"] = first_mod.version_guide
        if first_mod and first_mod.source_url:
            params["source_url"] = first_mod.source_url
        plan.parametres = params
        plan.save(update_fields=["parametres", "updated_at"])
    except Exception as exc:
        import logging
        logging.getLogger(__name__).info("provenance skip: %s", exc)

    try:
        from ai_engine.planning_assistant import generate_planning_message
        msg = generate_planning_message(
            plan, motif=motif, warnings=warnings,
            nb_taches=order,
            provenance=(plan.parametres or {}).get("provenance"),
        )
        plan.parametres = {**(plan.parametres or {}), "message_ia": msg}
        plan.save(update_fields=["parametres", "updated_at"])
    except Exception as exc:
        import logging
        logging.getLogger(__name__).info("message_ia skip: %s", exc)

    return plan


# ---------------------------------------------------------------------------
# Tâches et progression
# ---------------------------------------------------------------------------


def changer_statut_tache(task, statut):
    task.statut = statut
    task.date_realisation = timezone.now() if statut == "terminee" else None
    task.save(update_fields=["statut", "date_realisation"])
    return task


def progression_parcours(parcours):
    plan = active_planning(parcours)
    done = (
        TacheRevision.objects.filter(seance__planning__parcours_certification=parcours,
                                     statut="terminee").aggregate(m=Sum("duree_estimee"))["m"] or 0
    )
    if not plan:
        return {"pourcentage": None, "minutes_terminees": done, "minutes_totales": None}
    total = plan.volume_total_minutes or 0
    pct = round(min(100, 100 * done / total), 1) if total else None
    return {"pourcentage": pct, "minutes_terminees": done, "minutes_totales": total}


# ---------------------------------------------------------------------------
# Replanification automatique (ouverture / retard / disponibilités)
# ---------------------------------------------------------------------------


def needs_replan_on_open(parcours, plan=None):
    """True si le planning actif a des tâches non terminées en retard (date_prevue < aujourd'hui)."""
    plan = plan or active_planning(parcours)
    if not plan:
        return False
    today = timezone.localdate()
    return TacheRevision.objects.filter(
        seance__planning=plan,
    ).exclude(statut="terminee").filter(date_prevue__lt=today).exists()


def replanifier(parcours, motif="replanification", date_debut=None):
    """Recalcule le planning en conservant les tâches déjà cochées.

    Motifs typiques : progression, disponibilites, taches_en_retard, replanification.
    """
    return generer_planning(
        parcours,
        motif=motif,
        date_debut=date_debut,
        confirmer=True,
    )


def maybe_replan_on_open(parcours):
    """Si des tâches sont en retard à l'ouverture, régénère le planning restant."""
    if not needs_replan_on_open(parcours):
        return active_planning(parcours), False
    plan = replanifier(parcours, motif="taches_en_retard")
    return plan, True
