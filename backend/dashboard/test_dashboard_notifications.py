"""US19 tableau de bord, US24 notifications, US26 encouragement IA."""

from datetime import timedelta

import pytest
from django.utils import timezone

from dashboard.services import calculer_statistiques, signature_progression
from exam_requests.models import DemandeExamen, HistoriqueStatutDemande
from exams.models import MockExam, Option, Question, TentativeExamen
from journey.models import ParcoursCertification
from notifications.models import Notification

pytestmark = pytest.mark.django_db


@pytest.fixture
def parcours(student, certification):
    return ParcoursCertification.objects.create(student=student, certification=certification)


@pytest.fixture
def demande(parcours):
    d = DemandeExamen.objects.create(
        student=parcours.student,
        certification=parcours.certification,
        parcours_certification=parcours,
        code_certification=parcours.certification.code,
    )
    d.reference = f"DEM-2026-{d.pk:05d}"
    d.save(update_fields=["reference"])
    return d


def test_dashboard_returns_real_student_stats_only(api, student, admin, parcours, certification, make_certification):
    autre = make_certification(code="AWS-001", nom="AWS Practitioner")
    ParcoursCertification.objects.create(student=student, certification=autre, statut="obtenue",
                                         date_obtention=timezone.localdate())
    ParcoursCertification.objects.create(student=admin, certification=certification, statut="obtenue")

    api.force_authenticate(user=student)
    r = api.get("/api/v1/me/tableau-de-bord/")
    assert r.status_code == 200
    d = r.data
    assert d["student"]["first_name"] == "Amine"
    assert d["certifications"]["total"] == 2
    assert d["certifications"]["obtenues"] == 1
    assert d["certifications"]["en_cours"] == 1
    assert d["certifications"]["pourcentage_completion"] == 50
    assert sum(x["count"] for x in d["certifications"]["repartition"]) == 2
    assert d["certifications"]["en_cours_details"][0]["certification_id"] == certification.id
    assert d["certifications"]["obtenues_details"][0]["certification_id"] == autre.id
    assert d["examens"]["tentatives_terminees"] == 0
    assert d["examens"]["moyenne_pourcentage"] is None
    assert d["revision"]["taches_terminees"] == 0
    assert len(d["activites_recentes"]) >= 2
    assert d["jours_depuis_activite"] == 0

    api.force_authenticate(user=admin)
    assert api.get("/api/v1/me/tableau-de-bord/").status_code == 403


def test_dashboard_exam_stats_exclude_in_progress_and_foreign_attempts(api, student, admin, parcours, certification):
    exam = MockExam.objects.create(certification=certification, titre="Blanc Azure", duree_minutes=30,
                                   note_reussite=70, est_publie=True)
    q = Question.objects.create(exam=exam, texte="Q1", theme="A", position=1)
    Option.objects.create(question=q, texte="Bonne", est_correcte=True, position=1)
    limite = timezone.now() + timedelta(minutes=30)
    TentativeExamen.objects.create(student=student, examen=exam, statut="reussi", pourcentage=82,
                                   note_reussite=70, date_limite=limite, date_soumission=timezone.now())
    TentativeExamen.objects.create(student=student, examen=exam, statut="non_reussi", pourcentage=54,
                                   note_reussite=70, date_limite=limite, date_soumission=timezone.now())
    TentativeExamen.objects.create(student=student, examen=exam, statut="en_cours", pourcentage=None,
                                   note_reussite=70, date_limite=limite)
    TentativeExamen.objects.create(student=admin, examen=exam, statut="reussi", pourcentage=100,
                                   note_reussite=70, date_limite=limite, date_soumission=timezone.now())

    api.force_authenticate(user=student)
    d = api.get("/api/v1/me/tableau-de-bord/").data
    assert d["examens"]["tentatives_terminees"] == 2
    assert d["examens"]["moyenne_pourcentage"] == 68.0
    assert d["examens"]["meilleur_pourcentage"] == 82.0
    assert d["examens"]["reussites"] == 1
    assert d["examens"]["tentatives_en_cours"] == 1
    assert d["examens"]["note_reussite_examens"] == [70]


def test_admin_decision_creates_notification_and_history_and_sends_comment(api, admin, student, demande):
    api.force_authenticate(user=admin)
    r = api.patch(f"/api/v1/admin/demandes-examen/{demande.id}/", {
        "statut": "acceptee", "commentaire_administration": "Dossier complet, bonne chance !",
    }, format="json")
    assert r.status_code == 200
    assert r.data["statut"] == "acceptee"
    assert r.data["student_email"] == "etudiant@certiup.tn"
    demande.refresh_from_db()
    assert demande.statut == "acceptee"
    assert HistoriqueStatutDemande.objects.filter(demande=demande, nouveau_statut="acceptee").count() == 1
    notif = Notification.objects.get(demande=demande)
    assert notif.student == student
    assert notif.type == "demande_acceptee"
    assert notif.action_url == "/demandes"
    assert "Dossier complet" in notif.message
    assert demande.reference in notif.message


def test_unchanged_save_does_not_duplicate_notifications(demande):
    demande.save()
    assert Notification.objects.filter(demande=demande).count() == 0
    demande.commentaire_administration = "Premier commentaire"
    demande.save()
    demande.save()
    demande.save()
    assert Notification.objects.filter(demande=demande, type="commentaire_admin").count() == 1
    demande.statut = "refusee"
    demande.save()
    assert Notification.objects.filter(demande=demande).count() == 2
    assert Notification.objects.filter(demande=demande, type="demande_refusee").count() == 1


def test_notification_endpoints_isolate_students_and_allow_management(api, student, admin, demande, make_certification):
    autre_student = type(student).objects.create_user(email="autre@certiup.tn", password="MotDePasse123!",
                                                      first_name="Sara", last_name="Other")
    autre_cert = make_certification(code="OTHER-01", nom="Autre")
    Notification.objects.create(student=autre_student, type="demande_statut", titre="Autre", message="Privé")

    api.force_authenticate(user=admin)
    admin_list = api.get("/api/v1/me/notifications/")
    assert admin_list.status_code == 200 and admin_list.data["count"] == 0

    api.force_authenticate(user=student)
    assert api.get("/api/v1/me/notifications/non-lues/").data == {"count": 0}
    api.force_authenticate(user=admin)
    api.patch(f"/api/v1/admin/demandes-examen/{demande.id}/", {"statut": "en_cours_traitement"}, format="json")
    api.force_authenticate(user=student)
    listing = api.get("/api/v1/me/notifications/").data
    assert listing["count"] == 1 and listing["unread_count"] == 1
    nid = listing["results"][0]["id"]
    assert api.get(f"/api/v1/me/notifications/{nid}/").status_code == 200
    foreign_notif = Notification.objects.filter(student=autre_student).first()
    assert api.get(f"/api/v1/me/notifications/{foreign_notif.id}/").status_code == 404

    marked = api.patch(f"/api/v1/me/notifications/{nid}/", {"lue": True}, format="json")
    assert marked.status_code == 200 and marked.data["lue"] is True
    assert api.get("/api/v1/me/notifications/non-lues/").data == {"count": 0}
    assert api.get("/api/v1/me/notifications/?lue=false").data["results"] == []

    api.force_authenticate(user=admin)
    api.patch(f"/api/v1/admin/demandes-examen/{demande.id}/", {"statut": "acceptee"}, format="json")
    api.force_authenticate(user=student)
    assert api.post("/api/v1/me/notifications/marquer-toutes-lues/").data["unread_count"] == 0
    assert api.get("/api/v1/me/notifications/non-lues/").data == {"count": 0}
    assert api.delete("/api/v1/me/notifications/").data["supprimees"] == 2
    assert api.get("/api/v1/me/notifications/").data["count"] == 0
    assert Notification.objects.filter(student=autre_student).count() == 1


def test_encouragement_is_cached_and_regenerated_on_progress_change(api, student, parcours, certification, monkeypatch):
    calls = []
    def fake_chat(system, user, **kwargs):
        calls.append(user)
        return f"Message personnalisé #{len(calls)}"
    monkeypatch.setattr("ai_engine.llm.is_configured", lambda: True)
    monkeypatch.setattr("ai_engine.llm.chat_text", fake_chat)

    api.force_authenticate(user=student)
    first = api.get("/api/v1/me/encouragement/")
    assert first.status_code == 200 and first.data["source"] == "llm"
    assert first.data["regenerated"] is False
    assert "Message personnalisé #1" == first.data["message"]
    assert student.email not in calls[0] and student.first_name not in calls[0]
    assert '"certifications_obtenues": 0' in calls[0]

    cached = api.get("/api/v1/me/encouragement/")
    assert cached.data["message"] == first.data["message"] and len(calls) == 1

    regenerated = api.post("/api/v1/me/encouragement/regenerer/")
    assert regenerated.status_code == 200 and regenerated.data["message"] == "Message personnalisé #2"
    assert regenerated.data["regenerated"] is True

    parcours.statut = "obtenue"
    parcours.date_obtention = timezone.localdate()
    parcours.save()
    after = api.get("/api/v1/me/encouragement/")
    assert after.data["message"] == "Message personnalisé #3"
    assert len(calls) == 3


def test_encouragement_fallback_without_llm(api, student, parcours, monkeypatch):
    monkeypatch.setattr("ai_engine.llm.is_configured", lambda: False)
    api.force_authenticate(user=student)
    r = api.get("/api/v1/me/encouragement/")
    assert r.status_code == 200 and r.data["source"] == "fallback"
    assert len(r.data["message"]) > 20 and r.data["titre"]
    stats = calculer_statistiques(student)
    assert signature_progression(stats)


def test_encouragement_denied_for_admin(api, admin):
    api.force_authenticate(user=admin)
    assert api.get("/api/v1/me/encouragement/").status_code == 403
    assert api.post("/api/v1/me/encouragement/regenerer/").status_code == 403
