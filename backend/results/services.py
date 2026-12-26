"""Règles métier de déclaration et validation des résultats (US21, US22, US23)."""

from django.db import transaction
from django.utils import timezone

from exam_requests.models import DemandeExamen
from journey.models import ParcoursCertification

from .models import ISSUES, STATUTS_VALIDATION, ResultatDeclare


class ResultatError(Exception):
    def __init__(self, message, status_code=400, field=None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.field = field


def make_reference(resultat):
    return f"RES-{resultat.date_declaration:%Y}-{resultat.pk:05d}"


def eligibilite(student):
    """Parcours en cours sans déclaration active, avec demande acceptée le cas échéant."""
    actifs = ResultatDeclare.objects.filter(
        student=student, statut__in=["en_attente", "valide"]
    ).values_list("certification_id", flat=True)
    demandes = {
        d.certification_id: d
        for d in DemandeExamen.objects.filter(
            student=student, statut="acceptee"
        ).select_related("certification").order_by("date_demande", "id")
    }
    items = []
    for parcours in (
        ParcoursCertification.objects.filter(student=student, statut="en_cours",
                                             certification__est_active=True)
        .exclude(certification_id__in=actifs)
        .select_related("certification")
        .order_by("-created_at", "id")
    ):
        cert = parcours.certification
        demande = demandes.get(cert.id)
        items.append({
            "parcours_id": parcours.id,
            "certification": {
                "id": cert.id, "code": cert.code, "code_examen": cert.code_examen,
                "nom": cert.nom, "fournisseur": cert.fournisseur, "domaine": cert.domaine,
                "note_reussite": cert.note_reussite,
            },
            "demande_acceptee": (
                {"id": demande.id, "reference": demande.reference,
                 "date_souhaitee": demande.date_souhaitee} if demande else None
            ),
        })
    return items


@transaction.atomic
def declarer_resultat(student, payload):
    certification_id = payload["certification_id"]
    issue = payload["issue"]
    score = payload.get("score")
    date_examen = payload["date_examen"]
    reference_attestation = (payload.get("reference_attestation") or "").strip() or None
    justificatif = payload.get("justificatif")
    commentaire = (payload.get("commentaire_etudiant") or "").strip() or None

    if justificatif is None:
        raise ResultatError("Un document justificatif est obligatoire.", 400, "justificatif")

    if issue not in [code for code, _label in ISSUES]:
        raise ResultatError("Issue invalide. Valeurs possibles : reussi, non_reussi.", 400, "issue")
    if date_examen > timezone.localdate():
        raise ResultatError("La date de l'examen ne peut pas être dans le futur.", 400, "date_examen")
    if score is not None and (score < 0 or score > 100):
        raise ResultatError("Le score doit être compris entre 0 et 100.", 400, "score")

    parcours = ParcoursCertification.objects.select_related("certification").filter(
        student=student, certification_id=certification_id
    ).first()
    if parcours is None or parcours.statut != "en_cours":
        raise ResultatError(
            "Vous ne pouvez déclarer un résultat que pour une certification en cours dans votre parcours.",
            400, "certification_id",
        )
    if not parcours.certification.est_active:
        raise ResultatError("Cette certification n'est plus disponible.", 400, "certification_id")
    if ResultatDeclare.objects.filter(
        student=student, certification_id=certification_id, statut__in=["en_attente", "valide"]
    ).exists():
        raise ResultatError("Un résultat est déjà déclaré ou validé pour cette certification.", 409,
                            "certification_id")

    demande = (
        DemandeExamen.objects.filter(student=student, certification_id=certification_id,
                                     statut="acceptee")
        .order_by("-date_demande", "-id").first()
    )
    resultat = ResultatDeclare.objects.create(
        student=student, certification=parcours.certification, parcours=parcours, demande=demande,
        issue=issue, score=score, date_examen=date_examen,
        reference_attestation=reference_attestation, justificatif=justificatif,
        commentaire_etudiant=commentaire,
    )
    resultat.reference = make_reference(resultat)
    resultat.save(update_fields=["reference"])

    from notifications.services import notifier_nouveau_resultat

    notifier_nouveau_resultat(resultat)
    return resultat


@transaction.atomic
def valider_resultat(resultat, admin, statut, commentaire=None):
    if statut not in [code for code, _label in STATUTS_VALIDATION]:
        raise ResultatError("Statut invalide.", 400, "statut")
    if statut not in ("valide", "refuse"):
        raise ResultatError("Seules les décisions « valide » ou « refuse » sont possibles.", 400,
                            "statut")
    if resultat.statut != "en_attente":
        raise ResultatError("Ce résultat a déjà été traité.", 409, "statut")

    resultat.statut = statut
    resultat.date_validation = timezone.now()
    resultat.valide_par = admin
    if commentaire is not None:
        resultat.commentaire_administration = (commentaire or "").strip() or None
    resultat.save()

    if statut == "valide" and resultat.issue == "reussi" and resultat.parcours:
        parcours = resultat.parcours
        parcours.statut = "obtenue"
        parcours.date_obtention = parcours.date_obtention or resultat.date_examen
        parcours.save(update_fields=["statut", "date_obtention", "updated_at"])

    from notifications.services import notifier_validation_resultat

    notifier_validation_resultat(resultat)
    resultat.refresh_from_db()
    return resultat
