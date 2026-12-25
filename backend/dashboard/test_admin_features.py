"""US19 tableau de bord admin & US24 notifications par rôle."""

from datetime import timedelta

import pytest
from django.utils import timezone

from accounts.models import User
from exam_requests.models import DemandeExamen
from exams.models import MockExam, TentativeExamen
from journey.models import ParcoursCertification
from notifications.models import Notification

pytestmark = pytest.mark.django_db

ADMIN_DASH = "/api/v1/admin/tableau-de-bord/"
STUDENT_DASH = "/api/v1/me/tableau-de-bord/"
NOTIFS = "/api/v1/me/notifications/"


@pytest.fixture
def parcours(student, certification):
    return ParcoursCertification.objects.create(student=student, certification=certification, statut="en_cours")


def _make_exam(cert, titre, note=70):
    return MockExam.objects.create(
        certification=cert, titre=titre, duree_minutes=30, note_reussite=note, est_publie=True
    )


def _attempt(student, exam, statut, pct=None):
    return TentativeExamen.objects.create(
        student=student, examen=exam, statut=statut, pourcentage=pct,
        note_reussite=exam.note_reussite,
        date_limite=timezone.now() + timedelta(minutes=30),
        date_soumission=timezone.now() if statut != "en_cours" else None,
    )


def test_student_cannot_access_admin_dashboard(api, student, admin):
    api.force_authenticate(user=student)
    assert api.get(ADMIN_DASH).status_code == 403
    api.force_authenticate(user=admin)
    assert api.get(ADMIN_DASH).status_code == 200
    assert api.get(STUDENT_DASH).status_code == 403
    assert api.post("/api/v1/me/encouragement/regenerer/").status_code == 403


def test_admin_dashboard_reports_real_platform_statistics(api, student, admin, certification, make_certification):
    inactive = make_certification(code="OLD-01", nom="Ancienne", est_active=False)
    other_student = User.objects.create_user(email="s2@certiup.tn", password="MotDePasse123!",
                                             first_name="Leila", last_name="Trabelsi")
    inactive_student = User.objects.create_user(email="inactif@certiup.tn", password="MotDePasse123!",
                                                first_name="Karim", last_name="Inactif", is_active=False)

    p1 = ParcoursCertification.objects.create(student=student, certification=certification, statut="obtenue",
                                              date_obtention=timezone.localdate())
    ParcoursCertification.objects.create(student=other_student, certification=certification, statut="en_cours")
    ParcoursCertification.objects.create(student=inactive_student, certification=inactive, statut="abandonnee")

    exam = _make_exam(certification, "Blanc AZ-900", note=70)
    _attempt(student, exam, "reussi", 88)
    _attempt(other_student, exam, "non_reussi", 45)
    _attempt(other_student, exam, "en_cours")

    demande = DemandeExamen.objects.create(student=student, certification=certification,
                                           parcours_certification=p1, code_certification=certification.code,
                                           statut="acceptee", reference="DEM-2026-00001")
    DemandeExamen.objects.create(student=other_student, certification=inactive,
                                 code_certification=inactive.code, statut="soumise",
                                 reference="DEM-2026-00002")

    api.force_authenticate(user=admin)
    r = api.get(ADMIN_DASH)
    assert r.status_code == 200
    d = r.data
    assert d["general"]["total_students"] == 3
    assert d["general"]["active_students"] == 2
    assert d["general"]["total_certifications"] == 2
    assert d["general"]["active_certifications"] == 1
    assert d["general"]["inactive_certifications"] == 1
    assert d["general"]["total_certification_requests"] == 3
    assert d["general"]["total_exam_requests"] == 2
    assert d["general"]["completed_mock_exams"] == 2

    cert_stats = next(c for c in d["certifications"]["par_certification"] if c["id"] == certification.id)
    assert cert_stats["total_etudiants"] == 2
    assert cert_stats["obtenues"] == 1
    assert cert_stats["en_cours"] == 1
    assert cert_stats["taux_reussite"] == 50.0
    assert d["certifications"]["plus_populaires"][0]["id"] == certification.id
    assert [x["count"] for x in d["certifications"]["status_distribution"]] == [1, 1, 1]

    e = d["examens"]
    assert e["tentatives_terminees"] == 2
    assert e["tentatives_reussies"] == 1 and e["tentatives_non_reussies"] == 1
    assert e["taux_reussite_tentatives"] == 50.0 and e["taux_echec_tentatives"] == 50.0
    assert e["etudiants_ayant_reussi_au_moins_un_examen"] == 1
    assert e["etudiants_n_ayant_jamais_reussi"] == 2
    assert e["etudiants_ayant_echoue_au_moins_un_examen"] == 1
    assert e["etudiants_ayant_echoue_sans_jamais_reussir"] == 1
    assert e["moyenne_pourcentage"] == 66.5
    assert e["meilleur_pourcentage"] == 88.0 and e["plus_bas_pourcentage"] == 45.0
    assert e["notes_reussite_configurees"] == [70]

    s = d["etudiants"]
    assert s["total_inscrits"] == 3
    assert s["avec_certification_obtenue"] == 1 and s["sans_certification_obtenue"] == 2
    assert s["en_cours_de_certification"] == 1
    assert s["avec_examen_termine"] == 2
    assert s["avec_demande_examen_en_attente"] == 1
    assert len(s["performance_table"]) == 3
    row = next(x for x in s["performance_table"] if x["email"] == student.email)
    assert row["certifications_obtenues"] == 1 and row["progression_pourcentage"] == 100.0
    assert row["examens_termines"] == 1 and row["moyenne_examens"] == 88.0
    assert s["meilleures_progressions"][0]["email"] == student.email

    assert d["demandes"]["examens"]["total"] == 2
    assert d["demandes"]["examens"]["en_attente"] == 1
    assert d["demandes"]["examens"]["acceptee"] == 1
    assert d["demandes"]["examens"]["refusee"] == 0
    assert d["demandes"]["certifications"]["total"] == 3
    assert len(d["limitations"]) >= 1
    assert demande.reference in [x["reference"] for x in api.get("/api/v1/admin/demandes-examen/").data["results"]]


def test_new_exam_request_notifies_every_active_admin_once(api, student, admin, certification, parcours):
    second_admin = User.objects.create_user(email="admin2@certiup.tn", password="MotDePasse123!",
                                            first_name="Amina", last_name="Admin", role="admin")
    inactive_admin = User.objects.create_user(email="admin-off@certiup.tn", password="MotDePasse123!",
                                              first_name="Off", last_name="Admin", role="admin", is_active=False)

    api.force_authenticate(user=student)
    created = api.post("/api/v1/me/demandes-examen/", {"certification_id": certification.id}, format="json")
    assert created.status_code == 201
    demande = DemandeExamen.objects.get(pk=created.data["id"])

    notifs = Notification.objects.filter(type="nouvelle_demande_examen", demande=demande)
    assert notifs.count() == 2
    assert set(notifs.values_list("student_id", flat=True)) == {admin.id, second_admin.id}
    assert all(n.audience == "admin" and n.titre == "Nouvelle demande d'examen" for n in notifs)
    for n in notifs:
        assert "Amine Ben Salah" in n.message
        assert certification.nom in n.message
        assert demande.reference in n.message
        assert demande.date_demande.strftime("%d/%m/%Y à %H:%M") in n.message
        assert n.action_url == f"/admin/demandes?demande={demande.pk}"
        assert n.lue is False
    assert not Notification.objects.filter(student=student).exists()
    assert not Notification.objects.filter(student=inactive_admin).exists()

    demande.commentaire_administration = "Vérification en cours"
    demande.save()
    demande.reference = demande.reference
    demande.save()
    assert Notification.objects.filter(type="nouvelle_demande_examen", demande=demande).count() == 2


def test_new_exam_request_direct_orm_with_reference_notifies_once(admin, parcours, certification):
    demande = DemandeExamen.objects.create(
        student=parcours.student, certification=certification,
        parcours_certification=parcours, code_certification=certification.code,
        reference="DEM-2026-99999",
    )
    demande.save()
    assert Notification.objects.filter(student=admin, demande=demande,
                                       type="nouvelle_demande_examen").count() == 1


def test_admin_can_manage_notifications_with_strict_role_isolation(api, student, admin, certification, parcours):
    api.force_authenticate(user=student)
    created = api.post("/api/v1/me/demandes-examen/", {"certification_id": certification.id}, format="json")
    demande_id = created.data["id"]
    student_notif = Notification.objects.create(student=student, audience="student",
                                                type="demande_statut", titre="Étudiant", message="Privé")

    api.force_authenticate(user=admin)
    assert api.get("/api/v1/me/notifications/non-lues/").data == {"count": 1}
    listing = api.get(NOTIFS).data
    assert listing["count"] == 1 and listing["unread_count"] == 1
    n = listing["results"][0]
    assert n["audience"] == "admin" and n["demande_id"] == demande_id
    assert n["student_name"] == "Amine Ben Salah"
    assert n["certification_nom"] == certification.nom
    assert api.get(f"/api/v1/me/notifications/{student_notif.id}/").status_code == 404

    # Student decision notification remains private to the student.
    api.force_authenticate(user=admin)
    api.patch(f"/api/v1/admin/demandes-examen/{demande_id}/", {"statut": "acceptee"}, format="json")
    assert Notification.objects.filter(student=student, type="demande_acceptee").count() == 1
    assert api.get(NOTIFS).data["count"] == 1
    assert api.get(f"{NOTIFS}?lue=true").data["results"] == []

    admin_notif_id = n["id"]
    assert api.get(f"/api/v1/me/notifications/{admin_notif_id}/").status_code == 200
    marked = api.patch(f"/api/v1/me/notifications/{admin_notif_id}/", {"lue": True}, format="json")
    assert marked.status_code == 200 and marked.data["lue"] is True
    assert api.get("/api/v1/me/notifications/non-lues/").data == {"count": 0}
    assert api.get(f"{NOTIFS}?lue=false").data["results"] == []

    api.force_authenticate(user=student)
    assert api.get(f"/api/v1/me/notifications/{admin_notif_id}/").status_code == 404
    assert api.get(NOTIFS).data["count"] == 2
    assert api.post("/api/v1/me/notifications/marquer-toutes-lues/").data["modifiees"] == 2
    assert api.delete("/api/v1/me/notifications/").data["supprimees"] == 2

    api.force_authenticate(user=student)
    api.post("/api/v1/me/demandes-examen/", {"certification_id": certification.id}, format="json")
    api.force_authenticate(user=admin)
    assert api.get(NOTIFS).data["count"] == 2
    assert api.get("/api/v1/me/notifications/non-lues/").data == {"count": 1}
    assert api.post("/api/v1/me/notifications/marquer-toutes-lues/").data["modifiees"] == 1
    assert api.get("/api/v1/me/notifications/non-lues/").data == {"count": 0}
    assert api.delete(f"/api/v1/me/notifications/{admin_notif_id}/").status_code == 204
    assert api.delete("/api/v1/me/notifications/").data["supprimees"] == 1
    assert api.get(NOTIFS).data["count"] == 0
    assert Notification.objects.filter(student=admin).count() == 0


def test_admin_notification_action_url_points_to_existing_demand(api, student, admin, certification, parcours):
    api.force_authenticate(user=student)
    created = api.post("/api/v1/me/demandes-examen/", {"certification_id": certification.id}, format="json")
    api.force_authenticate(user=admin)
    notif = api.get(NOTIFS).data["results"][0]
    target = int(notif["action_url"].split("demande=")[1])
    assert target == created.data["id"]
    assert any(d["id"] == target for d in api.get("/api/v1/admin/demandes-examen/").data["results"])
