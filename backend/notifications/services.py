"""Création automatique des notifications liées aux demandes et résultats d'examen."""

from django.utils import timezone

from accounts.models import User
from exam_requests.models import STATUTS_DEMANDE

from .models import Notification

STATUTS_LABELS = dict(STATUTS_DEMANDE)


def creer_notification(destinataire, *, type, titre, message, demande=None, resultat=None,
                       action_url=None, audience="student"):
    return Notification.objects.create(
        student=destinataire,
        audience=audience,
        type=type,
        titre=titre,
        message=message,
        demande=demande,
        resultat=resultat,
        action_url=action_url,
    )


def notifier_nouvelle_demande(demande):
    """Notifie une seule fois chaque administrateur actif d'une nouvelle demande."""
    reference = demande.reference or f"Demande {demande.pk}"
    soumise_le = demande.date_demande.strftime("%d/%m/%Y à %H:%M")
    message = (
        f"Nouvelle demande d'examen : {demande.student.full_name} vient de soumettre "
        f"une demande pour passer l'examen de {demande.certification.nom} "
        f"({reference}), le {soumise_le}."
    )
    action_url = f"/admin/demandes?demande={demande.pk}"
    admins = User.objects.filter(role="admin", is_active=True).order_by("id")
    created = []
    for admin in admins:
        notif, was_created = Notification.objects.get_or_create(
            student=admin,
            demande=demande,
            type="nouvelle_demande_examen",
            defaults={
                "audience": "admin",
                "titre": "Nouvelle demande d'examen",
                "message": message,
                "action_url": action_url,
            },
        )
        if not was_created and (notif.message != message or notif.action_url != action_url):
            notif.message = message
            notif.action_url = action_url
            notif.save(update_fields=["message", "action_url"])
        if was_created:
            created.append(notif)
    return created


def notifier_demande(demande, ancien_statut, nouveau_statut, commentaire=None):
    """Crée une notification pour un changement réel de statut ou de commentaire.

    Une seule notification est créée par modification : le commentaire est
    intégré au message de la décision lorsqu'il accompagne un changement de statut.
    """
    reference = demande.reference or f"Demande {demande.pk}"
    cert_nom = demande.certification.nom
    action_url = "/demandes"
    commentaire = (commentaire or "").strip() or None
    complement = f"\nCommentaire de l'administration : {commentaire}" if commentaire else ""

    if nouveau_statut != ancien_statut:
        label = STATUTS_LABELS.get(nouveau_statut, nouveau_statut)
        if nouveau_statut == "acceptee":
            notif_type = "demande_acceptee"
            titre = "Demande d'examen acceptée"
            message = (
                f"Votre demande {reference} pour la certification « {cert_nom} » a été acceptée. "
                f"Vous pouvez désormais préparer votre passage d'examen.{complement}"
            )
        elif nouveau_statut == "refusee":
            notif_type = "demande_refusee"
            titre = "Demande d'examen refusée"
            message = (
                f"Votre demande {reference} pour la certification « {cert_nom} » a été refusée.{complement}"
            )
        else:
            notif_type = "demande_statut"
            titre = "Statut de votre demande mis à jour"
            message = (
                f"Votre demande {reference} pour la certification « {cert_nom} » est désormais "
                f"« {label} ».{complement}"
            )
        return creer_notification(
            demande.student, type=notif_type, titre=titre, message=message,
            demande=demande, action_url=action_url,
        )

    if commentaire:
        return creer_notification(
            demande.student,
            type="commentaire_admin",
            titre="Nouveau commentaire de l'administration",
            message=(
                f"L'administration a ajouté un commentaire à votre demande {reference} "
                f"(« {cert_nom} ») : {commentaire}"
            ),
            demande=demande,
            action_url=action_url,
        )
    return None


def notifier_nouveau_resultat(resultat):
    """Notifie une seule fois chaque administrateur actif d'un résultat déclaré."""
    reference = resultat.reference or f"Résultat {resultat.pk}"
    message = (
        f"Nouveau résultat déclaré : {resultat.student.full_name} a déclaré "
        f"« {resultat.get_issue_display().lower()} » à l'examen de "
        f"{resultat.certification.nom} ({reference}), avec un document justificatif à consulter."
    )
    action_url = f"/admin/resultats?resultat={resultat.pk}"
    admins = User.objects.filter(role="admin", is_active=True).order_by("id")
    created = []
    for admin in admins:
        notif, was_created = Notification.objects.get_or_create(
            student=admin,
            resultat=resultat,
            type="nouveau_resultat",
            defaults={
                "audience": "admin",
                "titre": "Nouveau résultat à valider",
                "message": message,
                "action_url": action_url,
            },
        )
        if was_created:
            created.append(notif)
    return created


def notifier_validation_resultat(resultat):
    complement = (
        f"\nCommentaire de l'administration : {resultat.commentaire_administration}"
        if resultat.commentaire_administration else ""
    )
    if resultat.statut == "valide":
        notif_type = "resultat_valide"
        titre = "Résultat validé"
        message = (
            f"Votre résultat {resultat.reference} pour la certification "
            f"« {resultat.certification.nom} » a été validé.{complement}"
        )
    else:
        notif_type = "resultat_refuse"
        titre = "Résultat refusé"
        message = (
            f"Votre résultat {resultat.reference} pour la certification "
            f"« {resultat.certification.nom} » a été refusé. "
            f"Vous pouvez déclarer un nouveau résultat.{complement}"
        )
    return creer_notification(
        resultat.student, type=notif_type, titre=titre, message=message,
        resultat=resultat, action_url="/resultats",
    )


def marquer_toutes_lues(destinataire, audience="student"):
    return Notification.objects.filter(
        student=destinataire, audience=audience, lue=False
    ).update(lue=True, date_lecture=timezone.now())
