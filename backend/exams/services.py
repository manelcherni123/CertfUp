"""Passage et correction des examens blancs (US14).

Sécurité : le score n'est jamais reçu du frontend. Il est recalculé ici, à
partir des réponses enregistrées en base et des bonnes réponses de la base.
"""

from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.db.models import Count
from django.utils import timezone

from journey.models import ParcoursCertification

from .models import MockExam, ReponseEtudiant, TentativeExamen

# Network latency tolerance after the deadline.
GRACE_SECONDS = 30


class ExamError(Exception):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def accessible_exams(student):
    """Published exams with at least one question whose certification is in the
    student's path (started or obtained) — business rule of US14."""
    cert_ids = ParcoursCertification.objects.filter(
        student=student, statut__in=("en_cours", "obtenue")
    ).values_list("certification_id", flat=True)
    return (
        MockExam.objects.filter(est_publie=True, certification_id__in=cert_ids)
        .annotate(nb_questions=Count("questions", distinct=True))
        .filter(nb_questions__gt=0)
        .select_related("certification")
    )


def get_accessible_exam(student, exam_id):
    try:
        return accessible_exams(student).get(pk=exam_id)
    except (MockExam.DoesNotExist, ValueError, TypeError):
        raise ExamError("Cet examen blanc n'est pas accessible.", 404)


def _expired(attempt, now=None):
    now = now or timezone.now()
    return now > attempt.date_limite + timedelta(seconds=GRACE_SECONDS)


@transaction.atomic
def start_attempt(student, exam):
    """Resumes the attempt in progress or starts a new one."""
    current = TentativeExamen.objects.select_for_update().filter(
        student=student, examen=exam, statut="en_cours"
    ).first()
    if current:
        if not _expired(current):
            return current, False
        grade(current, automatic=True)
    attempt = TentativeExamen.objects.create(
        student=student, examen=exam, note_reussite=exam.note_reussite,
        date_limite=timezone.now() + timedelta(minutes=exam.duree_minutes),
    )
    return attempt, True


def refresh_if_expired(attempt):
    if attempt.statut == "en_cours" and _expired(attempt):
        grade(attempt, automatic=True)
        attempt.refresh_from_db()
    return attempt


@transaction.atomic
def save_answers(attempt, answers):
    """Stores the selected options. Unknown questions/options are rejected."""
    if attempt.statut != "en_cours":
        raise ExamError("Cette tentative est déjà terminée.", 409)
    if _expired(attempt):
        raise ExamError("Le temps imparti est écoulé : les réponses ne peuvent plus être modifiées.",
                        409)
    questions = {q.id: q for q in attempt.examen.questions.prefetch_related("options")}
    for answer in answers:
        question = questions.get(answer["question_id"])
        if question is None:
            raise ExamError("Question inconnue pour cet examen.", 400)
        valid_ids = {o.id for o in question.options.all()}
        chosen = list(dict.fromkeys(answer["option_ids"]))
        if not set(chosen) <= valid_ids:
            raise ExamError("Option invalide pour cette question.", 400)
        response, _ = ReponseEtudiant.objects.get_or_create(tentative=attempt, question=question)
        response.options_selectionnees.set(chosen)
        response.save(update_fields=["updated_at"])
    return attempt


@transaction.atomic
def grade(attempt, automatic=False):
    """Computes the score server-side and freezes a correction snapshot."""
    attempt = TentativeExamen.objects.select_for_update().get(pk=attempt.pk)
    if attempt.statut != "en_cours":
        return attempt
    questions = list(attempt.examen.questions.prefetch_related("options").order_by("position"))
    responses = {
        r.question_id: r
        for r in attempt.reponses.prefetch_related("options_selectionnees")
    }
    score = 0
    for question in questions:
        options = list(question.options.all())
        correct = {o.id for o in options if o.est_correcte}
        response = responses.get(question.id)
        if response is None:
            response = ReponseEtudiant.objects.create(tentative=attempt, question=question)
            selected = set()
        else:
            selected = {o.id for o in response.options_selectionnees.all()}
        is_correct = bool(selected) and selected == correct
        response.est_correcte = is_correct
        response.points_obtenus = 1 if is_correct else 0
        response.correction = {
            "question": question.texte,
            "theme": question.theme,
            "position": question.position,
            "explication": question.explication,
            "repondue": bool(selected),
            "options": [
                {"id": o.id, "texte": o.texte, "est_correcte": o.est_correcte,
                 "selectionnee": o.id in selected}
                for o in options
            ],
        }
        response.save()
        score += response.points_obtenus
    now = timezone.now()
    total = len(questions)
    pct = (Decimal(score) * 100 / Decimal(total)).quantize(Decimal("0.01"), ROUND_HALF_UP) if total else Decimal(0)
    attempt.score = score
    attempt.score_max = total
    attempt.pourcentage = pct
    attempt.date_soumission = min(now, attempt.date_limite + timedelta(seconds=GRACE_SECONDS))
    attempt.duree_effective_secondes = max(0, int(
        (attempt.date_soumission - attempt.date_debut).total_seconds()
    ))
    attempt.statut = "reussi" if pct >= attempt.note_reussite else "non_reussi"
    attempt.soumise_automatiquement = automatic
    attempt.save()
    return attempt


def submit(attempt, answers=None):
    attempt = refresh_if_expired(attempt)
    if attempt.statut != "en_cours":
        return attempt  # already graded (possibly automatically at expiry)
    if answers:
        save_answers(attempt, answers)
    return grade(attempt)


def correction_payload(attempt):
    """Full correction — only for a submitted attempt."""
    items = sorted(attempt.reponses.all(), key=lambda r: r.correction.get("position", 0))
    details, themes = [], {}
    for response in items:
        c = response.correction
        details.append({
            "question_id": response.question_id,
            "position": c.get("position"),
            "question": c.get("question"),
            "theme": c.get("theme"),
            "explication": c.get("explication"),
            "repondue": c.get("repondue"),
            "est_correcte": response.est_correcte,
            "points_obtenus": response.points_obtenus,
            "options": c.get("options", []),
        })
        theme = themes.setdefault(c.get("theme") or "Général", {"total": 0, "correctes": 0})
        theme["total"] += 1
        theme["correctes"] += int(bool(response.est_correcte))
    return {
        "bonnes_reponses": sum(1 for d in details if d["est_correcte"]),
        "mauvaises_reponses": sum(1 for d in details if d["repondue"] and not d["est_correcte"]),
        "sans_reponse": sum(1 for d in details if not d["repondue"]),
        "par_theme": [{"theme": k, **v} for k, v in themes.items()],
        "questions": details,
    }


def exam_stats(student, exam):
    attempts = TentativeExamen.objects.filter(student=student, examen=exam)
    done = attempts.exclude(statut="en_cours")
    best = done.order_by("-pourcentage").first()
    last = done.order_by("-date_soumission").first()
    current = attempts.filter(statut="en_cours").first()
    if current and _expired(current):
        current = None
    return {
        "nb_tentatives": done.count(),
        "meilleur_pourcentage": best.pourcentage if best else None,
        "derniere_tentative": (
            {"id": last.id, "statut": last.statut, "pourcentage": last.pourcentage,
             "date_soumission": last.date_soumission} if last else None
        ),
        "tentative_en_cours": current.id if current else None,
        "reussites": done.filter(statut="reussi").count(),
    }


def selected_answers(attempt):
    return {
        r.question_id: [o.id for o in r.options_selectionnees.all()]
        for r in attempt.reponses.prefetch_related("options_selectionnees")
        if r.question_id
    }

