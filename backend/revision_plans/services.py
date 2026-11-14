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
        poids_num = float(module.poids_pourcent) if module.poids_pourcent is not None else None
        modules.append(planner.ModuleInput(
            id=module.id, titre=module.titre, poids_examen=module.poids_examen,
            duree_minutes=module.duree_estimee_minutes, chapitres=chapters,
            poids_pourcent=poids_num,
        ))
    return modules


def exam_inputs(certification):
    exams = MockExam.objects.filter(certification=certification, est_publie=True)
    return [planner.ExamInput(id=e.id, titre=e.titre, duree_minutes=e.duree_minutes)
            for e in exams if e.questions.exists()][:1]


def volume_for(parcours):
    """Returns (minutes, source) — uses official hours, then student estimate, then level default."""
    from catalog.plan_extractor import default_heures_preparation
    cert = parcours.certification
    if cert.duree_preparation_heures:
        return cert.duree_preparation_heures * 60, "certification"
    if parcours.volume_horaire_estime:
        return parcours.volume_horaire_estime * 60, "etudiant"
    # Estimation par niveau (paramètre code, pas saisie admin de contenu)
    heures = default_heures_preparation(cert)
    return heures * 60, "estimation_niveau"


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
    # Construction automatique du plan (guide officiel → compétences → minimal)
    # si aucun module exploitable n'existe encore.
    from catalog.plan_extractor import ensure_plan_for_certification
    if not cert.modules.exists():
        ensure_plan_for_certification(cert)
    modules = programme_inputs(cert)
    exams = exam_inputs(cert)
    volume, volume_source = volume_for(parcours)
    try:
        units, source = planner.build_units(modules, volume, exams)
    except planner.PlanningDataError as exc:
        raise PlanningError(exc.message, 400, exc.code, exc.champs)
    source_volume = "programme" if source == "programme" else volume_source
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

    # Transparence : badge de provenance pour l'étudiant
    confs = set(
        m.niveau_confiance for m in cert.modules.all() if getattr(m, "niveau_confiance", None)
    )
    if "officielle" in confs:
        provenance_label = "Plan basé sur le guide officiel de l'éditeur"
        first_mod = cert.modules.filter(niveau_confiance="officielle").first()
        if first_mod and first_mod.version_guide:
            provenance_label += f", version {first_mod.version_guide}"
    else:
        provenance_label = "Plan estimé à partir des compétences de la certification"
    if source_volume not in ("programme", "certification", "etudiant"):
        source_volume = "certification"  # mapping safe pour le choix modèle
        warnings.append(
            "Le volume horaire est une estimation selon le niveau de la certification "
            "(la fiche officielle ne publie pas de durée de préparation)."
        )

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
            "provenance": provenance_label,
            "niveau_confiance": "officielle" if "officielle" in confs else "estimee",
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
# Replanification (exigence Point 5)
# ---------------------------------------------------------------------------


def replanifier(parcours, motif="replanification"):
    """
    Une seule fonction qui :
    - garde les tâches déjà cochées (terminées),
    - supprime / recalcule les tâches futures non faites à partir d'aujourd'hui,
    - est appelée sur cochage, modification des disponibilités, ou ouverture
      du planning lorsqu'il y a des tâches en retard.
    """
    plan = active_planning(parcours)
    if not plan:
        return generer_planning(parcours, motif=motif, confirmer=True)

    # Tâches en retard → motif spécifique
    has_late = TacheRevision.objects.filter(
        seance__planning=plan, statut__in=("a_faire", "en_cours"),
        date_prevue__lt=timezone.localdate(),
    ).exists()
    if has_late and motif == "replanification":
        motif = "taches_en_retard"

    return generer_planning(parcours, motif=motif, confirmer=True)


def needs_replan_on_open(parcours):
    """True si le planning actif a des tâches en retard (appel à l'ouverture)."""
    plan = active_planning(parcours)
    if not plan:
        return False
    return TacheRevision.objects.filter(
        seance__planning=plan, statut__in=("a_faire", "en_cours"),
        date_prevue__lt=timezone.localdate(),
    ).exists()
