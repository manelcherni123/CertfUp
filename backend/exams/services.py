"""Business logic for the student mock-exam workflow (US14).

Kept out of the views so the scoring rules are easy to test and reuse.
"""

from django.db import transaction
from django.utils import timezone

from .models import AttemptAnswer, ExamAttempt


class ExamWorkflowError(Exception):
    """Base class for recoverable exam-workflow errors."""

    def __init__(self, detail, status_code):
        super().__init__(detail)
        self.detail = detail
        self.status_code = status_code


class AttemptAlreadySubmitted(ExamWorkflowError):
    def __init__(self):
        super().__init__("Cette tentative a déjà été soumise.", 409)


class EmptyExamError(ExamWorkflowError):
    def __init__(self):
        super().__init__(
            "Cet examen blanc ne contient aucune question.", 400
        )


class InvalidAnswersError(ExamWorkflowError):
    def __init__(self, detail="Les réponses soumises sont invalides."):
        super().__init__(detail, 400)


def get_or_create_attempt(student, exam):
    """Return the student's open attempt on ``exam`` or create a new one.

    Reusing the open attempt avoids creating a fresh attempt each time the
    student reloads the exam page.
    """
    if not exam.questions.exists():
        raise EmptyExamError()

    attempt = (
        ExamAttempt.objects.filter(
            student=student, exam=exam, statut="en_cours"
        )
        .order_by("-started_at")
        .first()
    )
    if attempt is None:
        attempt = ExamAttempt.objects.create(
            student=student,
            exam=exam,
            nb_questions=exam.questions.count(),
        )
    return attempt


@transaction.atomic
def submit_attempt(attempt, answers_data):
    """Validate the submitted answers, score the attempt and freeze it.

    ``answers_data`` is a list of ``{"question_id": int, "option_id": int|None}``.
    Raises :class:`ExamWorkflowError` subclasses on invalid input.
    """
    if attempt.statut == "termine":
        raise AttemptAlreadySubmitted()

    questions = {
        question.id: question
        for question in attempt.exam.questions.prefetch_related("options")
    }
    if not questions:
        raise EmptyExamError()

    selections = {}
    for answer in answers_data:
        question_id = answer["question_id"]
        option_id = answer.get("option_id")

        if question_id not in questions:
            raise InvalidAnswersError(
                "Une réponse référence une question qui n'appartient pas à "
                "cet examen."
            )
        if question_id in selections:
            raise InvalidAnswersError(
                "Une même question ne peut recevoir qu'une seule réponse."
            )

        selected = None
        if option_id is not None:
            selected = next(
                (
                    option
                    for option in questions[question_id].options.all()
                    if option.id == option_id
                ),
                None,
            )
            if selected is None:
                raise InvalidAnswersError(
                    "Une réponse référence une option invalide pour la question."
                )
        selections[question_id] = selected

    attempt.answers.all().delete()

    nb_correctes = 0
    for question_id, question in questions.items():
        selected = selections.get(question_id)
        is_correct = bool(selected and selected.est_correcte)
        nb_correctes += int(is_correct)
        AttemptAnswer.objects.create(
            attempt=attempt,
            question=question,
            selected_option=selected,
            est_correcte=is_correct,
        )

    nb_questions = len(questions)
    score = round(nb_correctes / nb_questions * 100) if nb_questions else 0

    attempt.nb_questions = nb_questions
    attempt.nb_correctes = nb_correctes
    attempt.score = score
    attempt.reussi = score >= attempt.exam.note_reussite
    attempt.statut = "termine"
    attempt.submitted_at = timezone.now()
    attempt.save(
        update_fields=[
            "nb_questions",
            "nb_correctes",
            "score",
            "reussi",
            "statut",
            "submitted_at",
        ]
    )
    return attempt
