"""US21/US22/US23 — déclaration, suivi et validation des résultats d'examen."""

from datetime import timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from accounts.models import User
from exam_requests.models import DemandeExamen
from journey.models import ParcoursCertification
from notifications.models import Notification
from results.models import ResultatDeclare

pytestmark = pytest.mark.django_db
ME_URL = "/api/v1/me/resultats/"
ADMIN_URL = "/api/v1/admin/resultats/"


@pytest.fixture(autouse=True)
def media_root(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    return tmp_path


@pytest.fixture
def admin_user(admin):
    admin.role = "admin"
    admin.save(update_fields=["role"])
    return admin


@pytest.fixture
def enrolled(student, certification):
    return ParcoursCertification.objects.create(student=student, certification=certification)


def justificatif(nom="attestation.pdf", contenu=b"%PDF-1.4\nAttestation de reussite\n"):
    return SimpleUploadedFile(nom, contenu, content_type="application/pdf")


def payload(certification, **kwargs):
    data = {
        "certification_id": certification.id,
        "issue": "reussi",
        "score": "82.50",
        "date_examen": timezone.localdate().isoformat(),
        "reference_attestation": "ATTEST-123",
        "justificatif": justificatif(),
        "commentaire_etudiant": "Passé en session normale.",
    }
    data.update(kwargs)
    return data


def test_eligibilite_and_declaration(api, student, certification, enrolled):
    api.force_authenticate(user=student)
    eligible = api.get(f"{ME_URL}eligibilite/").data
    assert [e["certification"]["id"] for e in eligible] == [certification.id]
    assert eligible[0]["demande_acceptee"] is None

    response = api.post(ME_URL, payload(certification), format="multipart")
    assert response.status_code == 201, response.data
    data = response.data
    assert data["reference"].startswith("RES-")
    assert data["statut"] == "en_attente"
    assert data["issue"] == "reussi"
    assert data["certification"]["id"] == certification.id
    assert data["justificatif_nom"] == "attestation.pdf"
    assert data["justificatif_taille"] > 0
    assert data["justificatif_url"] == f"{ME_URL}{data['id']}/justificatif/"
    assert api.get(f"{ME_URL}eligibilite/").data == []

    duplicate = api.post(ME_URL, payload(certification), format="multipart")
    assert duplicate.status_code == 409
    assert api.get(f"{ME_URL}{data['id']}/").data["id"] == data["id"]
    assert api.get(ME_URL).data["results"][0]["id"] == data["id"]


def test_declaration_rules(api, student, certification, enrolled, make_certification):
    api.force_authenticate(user=student)
    other = make_certification()
    assert api.post(ME_URL, payload(other), format="multipart").status_code == 400
    assert api.post(ME_URL, payload(certification, issue="inconnu"), format="multipart").status_code == 400
    assert api.post(ME_URL, payload(certification, score="120"), format="multipart").status_code == 400
    future = (timezone.localdate() + timedelta(days=3)).isoformat()
    assert api.post(ME_URL, payload(certification, date_examen=future), format="multipart").status_code == 400


def test_declaration_links_accepted_request(api, student, certification, enrolled):
    demande = DemandeExamen.objects.create(
        student=student, certification=certification,
        date_souhaitee=timezone.localdate(), statut="acceptee",
    )
    api.force_authenticate(user=student)
    eligible = api.get(f"{ME_URL}eligibilite/").data
    assert eligible[0]["demande_acceptee"]["id"] == demande.id
    response = api.post(ME_URL, payload(certification), format="multipart")
    assert response.status_code == 201
    assert response.data["demande"] == demande.id
    assert response.data["demande_reference"] == demande.reference


def test_admin_lists_and_validates_result(api, student, certification, enrolled, admin_user):
    demande = DemandeExamen.objects.create(
        student=student, certification=certification,
        date_souhaitee=timezone.localdate(), statut="acceptee",
    )
    api.force_authenticate(user=student)
    created = api.post(ME_URL, payload(certification), format="multipart").data
    assert Notification.objects.filter(audience="admin", type="nouveau_resultat",
                                       resultat_id=created["id"]).count() == 1

    api.force_authenticate(user=admin_user)
    listing = api.get(ADMIN_URL + "?statut=en_attente")
    assert listing.status_code == 200
    assert listing.data["count"] == 1
    row = listing.data["results"][0]
    assert row["student_email"] == student.email
    assert row["reference"] == created["reference"]
    assert row["demande_reference"] == demande.reference
    assert row["justificatif_nom"] == "attestation.pdf"
    assert row["justificatif_url"] == f"{ADMIN_URL}{created['id']}/justificatif/"
    doc = api.get(row["justificatif_url"])
    assert doc.status_code == 200
    assert b"Attestation de reussite" in b"".join(doc.streaming_content)
    assert 'inline' in doc["Content-Disposition"]
    assert api.get(row["justificatif_url"] + "?download=1")["Content-Disposition"].startswith("attachment")
    assert api.get(ADMIN_URL + "?q=" + student.email).data["count"] == 1

    decision = api.patch(
        f"{ADMIN_URL}{created['id']}/valider/",
        {"statut": "valide", "commentaire_administration": "Attestation conforme."},
        format="json",
    )
    assert decision.status_code == 200, decision.data
    assert decision.data["statut"] == "valide"
    assert decision.data["valide_par"] == admin_user.id

    enrolled.refresh_from_db()
    assert enrolled.statut == "obtenue"
    assert enrolled.date_obtention == timezone.localdate()
    notif = Notification.objects.get(student=student, type="resultat_valide")
    assert notif.resultat_id == created["id"]
    assert notif.action_url == "/resultats"
    assert "Attestation conforme." in notif.message
    admin_notifs = api.get("/api/v1/me/notifications/").data["results"]
    assert any(n["type"] == "nouveau_resultat" and n["resultat_reference"] == created["reference"]
               for n in admin_notifs)

    api.force_authenticate(user=student)
    student_notifs = api.get("/api/v1/me/notifications/").data["results"]
    assert any(n["type"] == "resultat_valide" and n["resultat_reference"] == created["reference"]
               for n in student_notifs)

    api.force_authenticate(user=admin_user)
    again = api.patch(f"{ADMIN_URL}{created['id']}/valider/", {"statut": "refuse"}, format="json")
    assert again.status_code == 409


def test_admin_refuses_result_allows_redeclaration(api, student, certification, enrolled, admin_user):
    api.force_authenticate(user=student)
    created = api.post(ME_URL, payload(certification, issue="non_reussi", score=""), format="multipart").data
    api.force_authenticate(user=admin_user)
    refused = api.patch(
        f"{ADMIN_URL}{created['id']}/valider/",
        {"statut": "refuse", "commentaire_administration": "Justificatif illisible."},
        format="json",
    )
    assert refused.status_code == 200
    enrolled.refresh_from_db()
    assert enrolled.statut == "en_cours"
    assert Notification.objects.filter(student=student, type="resultat_refuse").exists()

    api.force_authenticate(user=student)
    assert [e["certification"]["id"] for e in api.get(f"{ME_URL}eligibilite/").data] == [certification.id]
    redeclared = api.post(ME_URL, payload(certification), format="multipart")
    assert redeclared.status_code == 201
    assert redeclared.data["id"] != created["id"]


def test_permissions(api, admin_user, student, certification, enrolled):
    resultat = ResultatDeclare.objects.create(
        student=student, certification=certification, parcours=enrolled,
        issue="reussi", date_examen=timezone.localdate(),
    )
    api.force_authenticate(user=admin_user)
    assert api.get(ME_URL).status_code == 403
    api.force_authenticate(user=student)
    assert api.get(ADMIN_URL).status_code == 403
    assert api.patch(f"{ADMIN_URL}{resultat.id}/valider/", {"statut": "valide"},
                     format="json").status_code == 403
    api.force_authenticate(user=admin_user)
    assert api.patch("/api/v1/admin/resultats/99999/valider/", {"statut": "valide"},
                     format="json").status_code == 404


def test_justificatif_obligatoire_et_formats(api, student, certification, enrolled):
    api.force_authenticate(user=student)
    sans_fichier = payload(certification)
    sans_fichier.pop("justificatif")
    assert api.post(ME_URL, sans_fichier, format="multipart").status_code == 400

    mauvais = api.post(ME_URL, payload(certification, justificatif=justificatif("attestation.exe")),
                       format="multipart")
    assert mauvais.status_code == 400
    assert "justificatif" in mauvais.data

    trop_gros = api.post(
        ME_URL,
        payload(certification, justificatif=justificatif("gros.pdf", b"x" * (10 * 1024 * 1024 + 1))),
        format="multipart",
    )
    assert trop_gros.status_code == 400

    vide = api.post(ME_URL, payload(certification, justificatif=justificatif("vide.pdf", b"")),
                    format="multipart")
    assert vide.status_code == 400

    cree = api.post(ME_URL, payload(certification, justificatif=justificatif("preuve.png", b"\x89PNG\r\n")),
                    format="multipart")
    assert cree.status_code == 201
    assert cree.data["justificatif_nom"] == "preuve.png"
    assert api.get(f"{ME_URL}{cree.data['id']}/justificatif/").status_code == 200


def test_justificatif_acces_prive(api, admin_user, student, certification, enrolled):
    resultat = ResultatDeclare.objects.create(
        student=student, certification=certification, parcours=enrolled,
        issue="reussi", date_examen=timezone.localdate(),
        justificatif=justificatif("preuve.pdf"),
    )
    me_url = f"{ME_URL}{resultat.id}/justificatif/"
    admin_url = f"{ADMIN_URL}{resultat.id}/justificatif/"

    api.force_authenticate(user=student)
    assert api.get(me_url).status_code == 200
    assert api.get(admin_url).status_code == 403
    api.force_authenticate(user=admin_user)
    assert api.get(admin_url).status_code == 200
    assert api.get(me_url).status_code == 403
