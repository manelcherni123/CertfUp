"""Génération et adaptation du planning de révision (US12) — logique pure.

Algorithme déterministe et explicable (aucun modèle appris : les données
disponibles ne le justifient pas) :

1. **Charge de travail.** Le volume total provient, par ordre de priorité :
   (a) des durées renseignées sur les chapitres/modules du programme ;
   (b) du volume horaire de la fiche certification ;
   (c) d'une estimation saisie par l'étudiant, toujours signalée comme telle.
   Sans programme ou sans volume, aucun planning n'est généré (pas de
   planning fictif) : l'appelant reçoit une ``PlanningDataError`` explicite.
2. **Répartition.** Si les chapitres n'ont pas de durée, le volume est réparti
   entre modules selon la pondération officielle de l'examen (milieu de la
   fourchette « 25–30 % »), à défaut à parts égales ; dans un module, au
   prorata du nombre d'objectifs listés par chapitre. 10 % du temps de chaque
   module est réservé à une tâche de révision. Un examen blanc publié est
   ajouté en fin de planning avec sa durée réelle.
3. **Ordonnancement.** Les unités sont placées dans l'ordre du programme sur
   les jours disponibles, en séances de la durée souhaitée (plusieurs séances
   possibles par jour), sans jamais dépasser la disponibilité du jour. Une
   unité trop longue est découpée en parties.
4. **Vérification.** Total planifié = total restant ; aucune séance hors d'un
   jour disponible ni au-delà de sa durée.
5. **Adaptation.** Les minutes déjà terminées sont déduites unité par unité ;
   seul le reste est replanifié à partir de la date de reprise.
"""

import math
import re
from dataclasses import dataclass, field
from datetime import date, timedelta

ROUND = 5
MIN_CHUNK = 15
REVISION_RATIO = 0.12  # 10–15 % réservés révision + examen blanc
HORIZON_DAYS = 730
DEFAULT_SESSION = 90

JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre",
        "octobre", "novembre", "décembre"]


class PlanningDataError(Exception):
    """Insufficient data to build a coherent plan (never build a fake one)."""

    def __init__(self, message, code="donnees_insuffisantes", champs=None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.champs = champs or []


@dataclass
class ChapterInput:
    id: int
    titre: str
    duree_minutes: int | None
    nb_points: int
    points: list = field(default_factory=list)


@dataclass
class ModuleInput:
    id: int
    titre: str
    poids_examen: str | None
    duree_minutes: int | None
    chapitres: list
    poids_pourcent: float | None = None


@dataclass
class ExamInput:
    id: int
    titre: str
    duree_minutes: int


@dataclass
class WorkUnit:
    cle: str
    type_tache: str
    titre: str
    description: str
    minutes: int
    module_id: int | None = None
    chapitre_id: int | None = None
    module_titre: str | None = None
    exam_id: int | None = None
    divisible: bool = True


@dataclass
class PlannedTask:
    unit: WorkUnit
    minutes: int
    partie: int
    parties: int

    @property
    def titre(self):
        if self.parties > 1:
            return f"{self.unit.titre} (partie {self.partie}/{self.parties})"
        return self.unit.titre


@dataclass
class PlannedSession:
    date: date
    ordre: int
    capacite: int
    taches: list = field(default_factory=list)

    @property
    def minutes(self):
        return sum(t.minutes for t in self.taches)


def parse_weight(text):
    """'25–30 %' -> 27.5 ; '24 %' -> 24 ; '9,5 %' -> 9.5 ; None -> None."""
    if not text:
        return None
    numbers = [float(n.replace(",", ".")) for n in re.findall(r"\d+(?:[.,]\d+)?", text)]
    if not numbers:
        return None
    return sum(numbers[:2]) / len(numbers[:2])


def _bare_title(title):
    """Retire un préfixe « Étudier / Réviser » déjà présent dans d'anciennes données."""
    clean = re.sub(r"^(étudier|etudier|réviser|reviser)\s*[:\-–—]?\s*", "", title or "", flags=re.I)
    return clean.strip() or (title or "")


def _study_title(title):
    return f"Étudier : {_bare_title(title)}"


def _round(minutes):
    return max(ROUND, int(ROUND * round(minutes / ROUND)))


def build_units(modules, volume_minutes=None, exams=(), revision_ratio=REVISION_RATIO):
    """Returns (units, source) where source is 'programme' or 'volume'."""
    if not modules:
        raise PlanningDataError(
            "Le programme de formation (modules et chapitres) de cette certification n'est pas "
            "encore renseigné : un planning cohérent ne peut pas être généré.",
            code="programme_absent",
        )
    durations_known = all(
        (m.duree_minutes or (m.chapitres and all(c.duree_minutes for c in m.chapitres)))
        for m in modules
    )
    units = []
    if durations_known:
        source = "programme"
        for module in modules:
            if module.chapitres and all(c.duree_minutes for c in module.chapitres):
                study = {c.id: c.duree_minutes for c in module.chapitres}
            else:
                study = _split_module(module, module.duree_minutes)
            units.extend(_module_units(module, study, revision_ratio, scale=1.0))
    else:
        if not volume_minutes:
            raise PlanningDataError(
                "Le volume horaire de préparation n'est pas renseigné pour cette certification. "
                "Indiquez une estimation (en heures) pour générer le planning.",
                code="volume_absent", champs=["volume_horaire_estime"],
            )
        source = "volume"
        exam_minutes = sum(e.duree_minutes for e in exams)
        available = max(volume_minutes - exam_minutes, len(modules) * MIN_CHUNK)
        # Préférence au poids numérique (poids_pourcent) issu de l'extraction officielle.
        weights = []
        for m in modules:
            w = getattr(m, "poids_pourcent", None)
            if w is None:
                w = parse_weight(m.poids_examen)
            weights.append(w)
        if any(w is None for w in weights):
            weights = [1.0] * len(modules)
        total_weight = sum(weights)
        for module, weight in zip(modules, weights):
            module_minutes = available * weight / total_weight
            study_minutes = module_minutes * (1 - revision_ratio)
            study = _split_module(module, study_minutes)
            units.extend(_module_units(module, study, revision_ratio, scale=None,
                                       revision_minutes=module_minutes * revision_ratio))
    for exam in exams:
        units.append(WorkUnit(
            cle=f"examen:{exam.id}", type_tache="examen_blanc",
            titre=f"Examen blanc : {exam.titre}",
            description="Passer l'examen blanc dans les conditions réelles (chronométré).",
            minutes=exam.duree_minutes, exam_id=exam.id, divisible=False,
        ))
    return units, source


def _split_module(module, minutes):
    chapters = module.chapitres
    if not chapters:
        return {None: minutes}
    shares = [max(1, c.nb_points) for c in chapters]
    total = sum(shares)
    return {c.id: minutes * s / total for c, s in zip(chapters, shares)}


def _module_units(module, study, revision_ratio, scale=1.0, revision_minutes=None):
    units = []
    by_id = {c.id: c for c in module.chapitres}
    study_total = 0
    for chapter_id, minutes in study.items():
        chapter = by_id.get(chapter_id)
        minutes = _round(minutes)
        study_total += minutes
        if chapter:
            description = f"Module : {module.titre}."
            if chapter.points:
                description += " Objectifs : " + " ; ".join(chapter.points) + "."
            units.append(WorkUnit(
                cle=f"chapitre:{chapter.id}", type_tache="etude",
                titre=_study_title(chapter.titre),
                description=description, minutes=minutes, module_id=module.id,
                chapitre_id=chapter.id, module_titre=module.titre,
            ))
        else:
            units.append(WorkUnit(
                cle=f"module:{module.id}", type_tache="etude",
                titre=_study_title(module.titre),
                description=f"Module : {module.titre}.", minutes=minutes, module_id=module.id,
                module_titre=module.titre,
            ))
    if revision_minutes is None:
        revision_minutes = study_total * revision_ratio
    if revision_ratio > 0:
        units.append(WorkUnit(
            cle=f"revision:{module.id}", type_tache="revision",
            titre=f"Réviser le module : {_bare_title(module.titre)}",
            description="Relire les notes du module et refaire les points difficiles.",
            minutes=_round(revision_minutes), module_id=module.id, module_titre=module.titre,
        ))
    return units


def remaining_units(units, done_minutes):
    """Subtracts already completed minutes (by unit key) — used for adaptation."""
    remaining = []
    for unit in units:
        left = unit.minutes - done_minutes.get(unit.cle, 0)
        if not unit.divisible:
            if done_minutes.get(unit.cle, 0) >= unit.minutes:
                continue
            left = unit.minutes
        if left < ROUND:
            continue
        remaining.append(WorkUnit(**{**unit.__dict__, "minutes": _round(left)}))
    return remaining


def schedule(units, availability, start, session_minutes=None, horizon_days=HORIZON_DAYS):
    """Places units on available days.

    availability: {weekday (0=Monday): minutes}
    Returns (sessions, end_date).
    """
    if not availability or not any(v > 0 for v in availability.values()):
        raise PlanningDataError("Sélectionnez au moins un jour de disponibilité.",
                                code="disponibilites_absentes", champs=["disponibilites"])
    session_minutes = session_minutes or DEFAULT_SESSION
    longest_day = max(availability.values())
    for unit in units:
        if not unit.divisible and unit.minutes > longest_day:
            raise PlanningDataError(
                f"« {unit.titre} » dure {unit.minutes} min, soit plus que votre plus longue "
                f"disponibilité ({longest_day} min). Augmentez la durée d'au moins un jour.",
                code="disponibilite_insuffisante", champs=["disponibilites"],
            )
    queue = [[unit, unit.minutes, 0] for unit in units]  # unit, remaining, parts placed
    parts_needed = {}
    sessions = []
    day = start
    limit = start + timedelta(days=horizon_days)
    while queue and day <= limit:
        capacity_day = availability.get(day.weekday(), 0)
        ordre = 0
        while capacity_day >= MIN_CHUNK and queue:
            ordre += 1
            capacity = min(session_minutes, capacity_day)
            # an indivisible unit (mock exam) gets its own session of its real length
            if not queue[0][0].divisible:
                if queue[0][1] > capacity_day:
                    break
                capacity = max(capacity, queue[0][1])
            session = PlannedSession(date=day, ordre=ordre, capacite=capacity)
            free = capacity
            while queue and free >= ROUND:
                unit, left, placed = queue[0]
                if not unit.divisible:
                    if left > free:
                        break
                    session.taches.append(PlannedTask(unit, left, 1, 1))
                    free -= left
                    queue.pop(0)
                    continue
                if left <= free:
                    chunk = left
                elif free >= MIN_CHUNK:
                    chunk = free
                else:
                    break
                session.taches.append(PlannedTask(unit, chunk, placed + 1, 0))
                queue[0][1] -= chunk
                queue[0][2] += 1
                free -= chunk
                if queue[0][1] <= 0:
                    parts_needed[unit.cle] = queue[0][2]
                    queue.pop(0)
            if not session.taches:
                break
            sessions.append(session)
            capacity_day -= session.minutes
        day += timedelta(days=1)
    if queue:
        raise PlanningDataError(
            "Avec ces disponibilités, la préparation dépasserait deux ans. Ajoutez des jours "
            "ou augmentez la durée disponible.", code="horizon_depasse", champs=["disponibilites"],
        )
    for session in sessions:
        for task in session.taches:
            if task.parties == 0:
                task.parties = parts_needed[task.unit.cle]
    end = sessions[-1].date if sessions else None
    _verify(units, sessions, availability)
    return sessions, end


def _verify(units, sessions, availability):
    planned = sum(s.minutes for s in sessions)
    expected = sum(u.minutes for u in units)
    if planned != expected:
        raise PlanningDataError("Vérification de cohérence échouée (total planifié).",
                                code="incoherence")
    per_day = {}
    for session in sessions:
        per_day[session.date] = per_day.get(session.date, 0) + session.minutes
    for day, minutes in per_day.items():
        if minutes > availability.get(day.weekday(), 0):
            raise PlanningDataError("Vérification de cohérence échouée (disponibilité).",
                                    code="incoherence")


def target_warning(end_date, target, total_minutes, availability, start):
    """Explains when the estimated end date exceeds the student's target date."""
    if not target or not end_date or end_date <= target:
        return None
    weeks = max(1, math.ceil((target - start).days / 7))
    needed = math.ceil(total_minutes / weeks)
    weekly = sum(availability.values())
    return (
        f"La fin estimée ({format_date(end_date)}) dépasse votre objectif "
        f"({format_date(target)}). Il faudrait environ {needed} min par semaine, contre "
        f"{weekly} min actuellement disponibles."
    )


def format_date(value):
    return f"{value.day} {MOIS[value.month - 1]} {value.year}"


def session_title(session):
    day = session.date
    label = f"{JOURS[day.weekday()].capitalize()} {day.day} {MOIS[day.month - 1]}"
    return f"Séance {session.ordre} — {label}" if session.ordre > 1 else f"Séance du {label.lower()}"
