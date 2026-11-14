"""Business logic for official certification exam requests (US15 / US16)."""

from django.db import IntegrityError, transaction

from catalog.models import Certification

from .models import ExamRequest


class ExamRequestError(Exception):
    def __init__(self, detail, status_code):
        super().__init__(detail)
        self.detail = detail
        self.status_code = status_code


@transaction.atomic
def create_exam_request(student, certification_id, message=None):
    """Create an exam request for ``student`` after validating business rules.

    The student always comes from the authenticated request, never from the
    payload. Raises :class:`ExamRequestError` on invalid input.
    """
    try:
        certification = Certification.objects.get(pk=certification_id)
    except (Certification.DoesNotExist, ValueError, TypeError):
        raise ExamRequestError(
            "Cette certification n'existe pas.", 400
        )

    if not certification.est_active:
        raise ExamRequestError(
            "Cette certification n'est pas disponible.", 400
        )

    if ExamRequest.objects.filter(
        student=student, certification=certification, statut="en_attente"
    ).exists():
        raise ExamRequestError(
            "Vous avez déjà une demande en attente pour cette certification.",
            409,
        )

    try:
        return ExamRequest.objects.create(
            student=student,
            certification=certification,
            message=message or None,
        )
    except IntegrityError:
        # Race condition: a concurrent request was created first.
        raise ExamRequestError(
            "Vous avez déjà une demande en attente pour cette certification.",
            409,
        )
