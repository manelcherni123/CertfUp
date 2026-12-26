"""Création et consultation des demandes de passage d'examen (US15, US16)."""

from django.db import transaction
from django.utils import timezone

from journey.models import ParcoursCertification

from .models import STATUTS_DEMANDE, STATUTS_OUVERTS, DemandeExamen, HistoriqueStatutDemande


class DemandeError(Exception):
    def __init__(self, message, status_code=400, field=None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.field = field


def eligible_parcours(student):
    """Certifications in progress without an open request."""
    open_certs = DemandeExamen.objects.filter(
        student=student, statut__in=STATUTS_OUVERTS
    ).values_list("certification_id", flat=True)
    return (
        ParcoursCertification.objects.filter(student=student, statut="en_cours",
                                             certification__est_active=True)
        .exclude(certification_id__in=open_certs)
        .select_related("certification")
    )


def make_reference(demande):
    return f"DEM-{demande.date_demande:%Y}-{demande.pk:05d}"


@transaction.atomic
def creer_demande(student, certification_id, date_souhaitee=None, informations=None):
    parcours = ParcoursCertification.objects.select_related("certification").filter(
        student=student, certification_id=certification_id
    ).first()
    if parcours is None or parcours.statut != "en_cours":
        raise DemandeError(
            "Vous ne pouvez demander le passage que pour une certification en cours dans "
            "votre parcours.", 400, "certification_id",
        )
    if not parcours.certification.est_active:
        raise DemandeError("Cette certification n'est plus disponible.", 400, "certification_id")
    if DemandeExamen.objects.filter(student=student, certification_id=certification_id,
                                    statut__in=STATUTS_OUVERTS).exists():
        raise DemandeError("Une demande est déjà en cours pour cette certification.", 409,
                           "certification_id")
    if date_souhaitee and date_souhaitee <= timezone.localdate():
        raise DemandeError("La date souhaitée doit être postérieure à aujourd'hui.", 400,
                           "date_souhaitee")
    cert = parcours.certification
    demande = DemandeExamen.objects.create(
        student=student, certification=cert, parcours_certification=parcours,
        code_certification=cert.code_examen or cert.code, date_souhaitee=date_souhaitee,
        informations_complementaires=(informations or "").strip() or None,
    )
    demande.reference = make_reference(demande)
    demande.save(update_fields=["reference"])
    from notifications.services import notifier_nouvelle_demande

    notifier_nouvelle_demande(demande)
    HistoriqueStatutDemande.objects.create(
        demande=demande, ancien_statut=None, nouveau_statut="soumise",
        commentaire="Demande créée par l'étudiant.",
    )
    return demande


@transaction.atomic
def changer_statut_demande(demande, nouveau_statut, commentaire=None):
    """Traite une demande côté administration ; les signaux créent historique et notification."""
    if nouveau_statut not in [code for code, _label in STATUTS_DEMANDE]:
        raise DemandeError("Statut invalide.", 400, "statut")
    if commentaire is not None:
        demande.commentaire_administration = (commentaire or "").strip() or None
    demande.statut = nouveau_statut
    demande.save()
    demande.refresh_from_db()
    return demande
