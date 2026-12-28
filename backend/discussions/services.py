from django.db.models import Max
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


def mes_canaux(user):
    """Canaux de discussion où l'utilisateur est impliqué, avec dernier message.

    Un canal = une certification. On inclut les certifications où l'utilisateur a
    publié au moins un message, et (pour les étudiants) celles de son parcours.
    """
    ids = set(
        Message.objects.filter(auteur=user).values_list("certification_id", flat=True).distinct()
    )
    if user.role != "admin":
        ids.update(
            Certification.objects.filter(parcours__student=user).values_list("id", flat=True)
        )
        certs = Certification.objects.filter(id__in=ids, est_active=True)
    else:
        certs = Certification.objects.filter(id__in=ids)

    certs = list(certs.annotate(last_message_id=Max("messages__id")))
    certs.sort(key=lambda c: (c.last_message_id or 0), reverse=True)

    last_ids = [c.last_message_id for c in certs if c.last_message_id]
    last_by_cert = {}
    if last_ids:
        for m in Message.objects.filter(id__in=last_ids).select_related("auteur", "certification"):
            last_by_cert[m.certification_id] = m

    channels = []
    for c in certs:
        m = last_by_cert.get(c.id)
        channels.append({
            "certification": {
                "id": c.id,
                "nom": c.nom,
                "code": c.code_examen or c.code,
                "fournisseur": c.fournisseur,
                "domaine": c.domaine,
            },
            "last_message": None if m is None else {
                "id": m.id,
                "contenu": m.contenu[:140],
                "auteur_nom": m.auteur.full_name or "Utilisateur",
                "est_moi": m.auteur_id == user.id,
                "date_publication": m.date_publication,
            },
        })
    return channels