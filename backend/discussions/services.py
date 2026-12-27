from django.http import Http404

from catalog.models import Certification

from .models import Message

TAILLE_PAGE = 50


def certification_accessible(user, certification_id):
    """Même règle que le catalogue : un étudiant ne voit que les fiches actives."""
    qs = Certification.objects.all()
    if user.role != "admin":
        qs = qs.filter(est_active=True)
    certification = qs.filter(pk=certification_id).first()
    if certification is None:
        raise Http404("Certification introuvable.")
    return certification


def derniers_messages(certification, avant=None):
    """Les TAILLE_PAGE messages les plus récents (avant l'id ``avant``), en ordre
    chronologique, et un indicateur « il en existe de plus anciens »."""
    qs = Message.objects.filter(certification=certification).select_related(
        "auteur", "reponse_a__auteur"
    )
    if avant is not None:
        qs = qs.filter(id__lt=avant)
    lot = list(qs.order_by("-id")[: TAILLE_PAGE + 1])
    return lot[:TAILLE_PAGE][::-1], len(lot) > TAILLE_PAGE