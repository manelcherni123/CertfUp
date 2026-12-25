"""US14 — passage et correction des examens blancs (correction côté serveur)."""

from datetime import timedelta

import pytest
from django.utils import timezone

from exams.models import MockExam, Option, TentativeExamen
from exams.serializers import MockExamWriteSerializer
from journey.models import ParcoursCertification

pytestmark = pytest.mark.django_db


@pytest.fixture
def exam(certification):
    serializer = MockExamWriteSerializer(data={
        "certification_id": certification.id, "titre": "Examen blanc test", "duree_minutes": 20,
        "note_reussite": 60, "consignes": "Lisez attentivement.",
        "questions": [
            {"texte": "Q1 unique ?", "theme": "Thème A", "explication": "Parce que A.",
             "options": [{"texte": "A", "est_correcte": True}, {"texte": "B", "est_correcte": False}]},
            {"texte": "Q2 multiple ?", "theme": "Thème B", "explication": "",
             "options": [{"texte": "C", "est_correcte": True}, {"texte": "D", "est_correcte": True},
                         {"texte": "E", "est_correcte": False}]},
            {"texte": "Q3 ?", "theme": "Thème A",
             "options": [{"texte": "F", "est_correcte": False}, {"texte": "G", "est_correcte": True}]},
        ],
    })
    serializer.is_valid(raise_exception=True)
    return serializer.save()


@pytest.fixture
def enrolled(student, certification):
    return ParcoursCertification.objects.create(student=student, certification=certification)


def correct_ids(exam):
    return {q.id: [o.id for o in q.options.all() if o.est_correcte] for q in exam.questions.all()}


def test_access_requires_certification_in_path(api, student, exam):
    api.force_authenticate(user=student)
    assert api.get("/api/v1/me/examens-blancs/").data == []
    assert api.post(f"/api/v1/me/examens-blancs/{exam.id}/tentatives/").status_code == 404
    ParcoursCertification.objects.create(student=student, certification=exam.certification)
    listing = api.get("/api/v1/me/examens-blancs/").data
    assert len(listing) == 1 and listing[0]["nb_questions"] == 3
    exam.est_publie = False
    exam.save()
    assert api.get("/api/v1/me/examens-blancs/").data == []


def test_correct_answers_hidden_before_submission(api, student, exam, enrolled):
    api.force_authenticate(user=student)
    started = api.post(f"/api/v1/me/examens-blancs/{exam.id}/tentatives/")
    assert started.status_code == 201
    payload = str(started.data)
    assert "est_correcte" not in payload and "explication" not in payload
    q2 = started.data["questions"][1]
    assert q2["type_reponse"] == "multiple" and q2["nb_reponses_attendues"] == 2
    assert 0 < started.data["secondes_restantes"] <= 20 * 60
    resumed = api.post(f"/api/v1/me/examens-blancs/{exam.id}/tentatives/")
    assert resumed.status_code == 200 and resumed.data["id"] == started.data["id"]


def test_answers_saved_while_navigating(api, student, exam, enrolled):
    api.force_authenticate(user=student)
    attempt = api.post(f"/api/v1/me/examens-blancs/{exam.id}/tentatives/").data
    q1 = attempt["questions"][0]
    saved = api.put(f"/api/v1/me/tentatives/{attempt['id']}/reponses/", {
        "reponses": [{"question_id": q1["id"], "option_ids": [q1["options"][1]["id"]]}]},
        format="json")
    assert saved.status_code == 200
    again = api.get(f"/api/v1/me/tentatives/{attempt['id']}/").data
    assert again["reponses"][str(q1["id"])] == [q1["options"][1]["id"]]
    foreign = Option.objects.exclude(question_id=q1["id"]).first()
    bad = api.put(f"/api/v1/me/tentatives/{attempt['id']}/reponses/", {
        "reponses": [{"question_id": q1["id"], "option_ids": [foreign.id]}]}, format="json")
    assert bad.status_code == 400


def test_server_side_grading_ignores_client_score(api, student, exam, enrolled):
    api.force_authenticate(user=student)
    attempt = api.post(f"/api/v1/me/examens-blancs/{exam.id}/tentatives/").data
    answers = correct_ids(exam)
    q1, q2, q3 = [q["id"] for q in attempt["questions"]]
    body = {
        "score": 100, "pourcentage": 100, "statut": "reussi",  # tampering attempt: ignored
        "reponses": [
            {"question_id": q1, "option_ids": answers[q1]},
            {"question_id": q2, "option_ids": answers[q2][:1]},  # incomplete multi-answer
        ],
    }
    result = api.post(f"/api/v1/me/tentatives/{attempt['id']}/soumettre/", body, format="json")
    assert result.status_code == 200
    assert result.data["score"] == 1 and result.data["score_max"] == 3
    assert result.data["pourcentage"] == "33.33"
    assert result.data["statut"] == "non_reussi"
    correction = result.data["correction"]
    assert correction["bonnes_reponses"] == 1
    assert correction["mauvaises_reponses"] == 1
    assert correction["sans_reponse"] == 1
    first = correction["questions"][0]
    assert first["explication"] == "Parce que A."
    assert any(o["est_correcte"] and o["selectionnee"] for o in first["options"])
    # Re-submitting returns the frozen result.
    again = api.post(f"/api/v1/me/tentatives/{attempt['id']}/soumettre/", {
        "reponses": [{"question_id": q3, "option_ids": answers[q3]}]}, format="json")
    assert again.data["score"] == 1


def test_pass_and_history(api, student, exam, enrolled):
    api.force_authenticate(user=student)
    attempt = api.post(f"/api/v1/me/examens-blancs/{exam.id}/tentatives/").data
    answers = correct_ids(exam)
    result = api.post(f"/api/v1/me/tentatives/{attempt['id']}/soumettre/", {
        "reponses": [{"question_id": k, "option_ids": v} for k, v in answers.items()]},
        format="json")
    assert result.data["statut"] == "reussi" and result.data["pourcentage"] == "100.00"
    history = api.get("/api/v1/me/tentatives/").data
    assert len(history) == 1 and history[0]["statut"] == "reussi"
    stats = api.get(f"/api/v1/me/examens-blancs/{exam.id}/").data["statistiques"]
    assert stats["nb_tentatives"] == 1 and stats["reussites"] == 1


def test_time_limit_enforced(api, student, exam, enrolled):
    api.force_authenticate(user=student)
    attempt = api.post(f"/api/v1/me/examens-blancs/{exam.id}/tentatives/").data
    TentativeExamen.objects.filter(pk=attempt["id"]).update(
        date_limite=timezone.now() - timedelta(minutes=5))
    q1 = attempt["questions"][0]["id"]
    late = api.put(f"/api/v1/me/tentatives/{attempt['id']}/reponses/", {
        "reponses": [{"question_id": q1, "option_ids": correct_ids(exam)[q1]}]}, format="json")
    assert late.status_code == 409
    detail = api.get(f"/api/v1/me/tentatives/{attempt['id']}/").data
    assert detail["statut"] == "non_reussi" and detail["soumise_automatiquement"] is True
    assert detail["score"] == 0


def test_attempts_are_private(api, student, exam, enrolled):
    api.force_authenticate(user=student)
    attempt = api.post(f"/api/v1/me/examens-blancs/{exam.id}/tentatives/").data
    other = student.__class__.objects.create_user(email="z@certiup.tn", password="MotDePasse123!",
                                                  first_name="Z", last_name="Z")
    api.force_authenticate(user=other)
    assert api.get(f"/api/v1/me/tentatives/{attempt['id']}/").status_code == 404
    assert api.post(f"/api/v1/me/tentatives/{attempt['id']}/soumettre/", {},
                    format="json").status_code == 404
    assert api.get("/api/v1/me/tentatives/").data == []


def test_admin_edit_keeps_attempt_correction(api, admin, student, exam, enrolled):
    api.force_authenticate(user=student)
    attempt = api.post(f"/api/v1/me/examens-blancs/{exam.id}/tentatives/").data
    api.post(f"/api/v1/me/tentatives/{attempt['id']}/soumettre/", {}, format="json")
    api.force_authenticate(user=admin)
    detail = api.get(f"/api/v1/admin/examens-blancs/{exam.id}/").data
    assert detail["nb_tentatives"] == 1
    kept = detail["questions"][0]
    payload = {
        "certification_id": exam.certification_id, "titre": exam.titre, "duree_minutes": 20,
        "note_reussite": 60,
        "questions": [{"id": kept["id"], "texte": "Q1 reformulée ?", "theme": "Thème A",
                       "options": [{"id": o["id"], "texte": o["texte"],
                                    "est_correcte": o["est_correcte"]} for o in kept["options"]]}],
    }
    updated = api.put(f"/api/v1/admin/examens-blancs/{exam.id}/", payload, format="json")
    assert updated.status_code == 200 and updated.data["questions"][0]["id"] == kept["id"]
    assert MockExam.objects.get(pk=exam.id).questions.count() == 1
    api.force_authenticate(user=student)
    correction = api.get(f"/api/v1/me/tentatives/{attempt['id']}/").data["correction"]
    assert len(correction["questions"]) == 3  # snapshot preserved


def test_admin_publish_toggle(api, admin, exam):
    api.force_authenticate(user=admin)
    assert api.post(f"/api/v1/admin/examens-blancs/{exam.id}/depublier/").data["est_publie"] is False
    assert api.post(f"/api/v1/admin/examens-blancs/{exam.id}/publier/").data["est_publie"] is True
