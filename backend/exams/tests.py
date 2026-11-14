import pytest

from exams.models import MockExam, Option, Question

pytestmark = pytest.mark.django_db

URL = "/api/v1/admin/examens-blancs/"


def exam_payload(certification, **overrides):
    payload = {
        "certification_id": certification.id,
        "titre": "Examen blanc Azure Fundamentals",
        "duree_minutes": 45,
        "note_reussite": 70,
        "questions": [
            {
                "texte": "Qu'est-ce que le cloud computing ?",
                "theme": "Concepts cloud",
                "explication": "Le cloud permet d'utiliser des ressources à la demande.",
                "options": [
                    {"texte": "Des serveurs à la demande", "est_correcte": True},
                    {"texte": "Un type de contrat", "est_correcte": False},
                    {"texte": "Un langage de programmation", "est_correcte": False},
                    {"texte": "Une base de données", "est_correcte": False},
                ],
            },
            {
                "texte": "Quel service Azure héberge des machines virtuelles ?",
                "theme": "Services Azure",
                "explication": "Azure Virtual Machines.",
                "options": [
                    {"texte": "Azure VM", "est_correcte": True},
                    {"texte": "Azure Blob", "est_correcte": False},
                ],
            },
        ],
    }
    payload.update(overrides)
    return payload


def test_admin_list_exams(api, admin, make_certification):
    first = make_certification()
    second = make_certification()
    api.force_authenticate(user=admin)
    api.post(URL, exam_payload(first), format="json")
    api.post(URL, exam_payload(second, titre="Autre examen"), format="json")
    response = api.get(URL)
    assert response.status_code == 200
    results = response.data.get("results", response.data)
    assert len(results) == 2
    assert all(item["nb_questions"] == 2 for item in results)


def test_admin_create_exam_ok(api, admin, certification):
    api.force_authenticate(user=admin)
    response = api.post(URL, exam_payload(certification), format="json")
    assert response.status_code == 201
    assert response.data["nb_questions"] == 2
    assert MockExam.objects.count() == 1
    assert Question.objects.count() == 2
    assert Option.objects.count() == 6


def test_admin_create_exam_without_question(api, admin, certification):
    api.force_authenticate(user=admin)
    response = api.post(
        URL, exam_payload(certification, questions=[]), format="json"
    )
    assert response.status_code == 400
    assert "questions" in response.data


def test_question_too_few_options(api, admin, certification):
    api.force_authenticate(user=admin)
    payload = exam_payload(certification)
    payload["questions"][0]["options"] = [
        {"texte": "Seule option", "est_correcte": True}
    ]
    response = api.post(URL, payload, format="json")
    assert response.status_code == 400


def test_question_too_many_options(api, admin, certification):
    api.force_authenticate(user=admin)
    payload = exam_payload(certification)
    payload["questions"][0]["options"] = [
        {"texte": f"Option {i}", "est_correcte": i == 0} for i in range(7)
    ]
    response = api.post(URL, payload, format="json")
    assert response.status_code == 400


def test_question_without_correct_option(api, admin, certification):
    api.force_authenticate(user=admin)
    payload = exam_payload(certification)
    for option in payload["questions"][0]["options"]:
        option["est_correcte"] = False
    response = api.post(URL, payload, format="json")
    assert response.status_code == 400


def test_question_missing_texte_or_theme(api, admin, certification):
    api.force_authenticate(user=admin)
    payload = exam_payload(certification)
    del payload["questions"][0]["theme"]
    response = api.post(URL, payload, format="json")
    assert response.status_code == 400


def test_duree_out_of_range(api, admin, certification):
    api.force_authenticate(user=admin)
    response = api.post(
        URL, exam_payload(certification, duree_minutes=500), format="json"
    )
    assert response.status_code == 400
    assert "duree_minutes" in response.data


def test_note_reussite_out_of_range(api, admin, certification):
    api.force_authenticate(user=admin)
    response = api.post(
        URL, exam_payload(certification, note_reussite=150), format="json"
    )
    assert response.status_code == 400
    assert "note_reussite" in response.data


def test_exam_title_unique_per_certification(api, admin, certification):
    """Sprint 2 : plusieurs examens blancs par certification, titres distincts."""
    api.force_authenticate(user=admin)
    first = api.post(URL, exam_payload(certification), format="json")
    assert first.status_code == 201
    second = api.post(URL, exam_payload(certification, titre="Examen blanc n°2"), format="json")
    assert second.status_code == 201
    duplicate = api.post(URL, exam_payload(certification), format="json")
    assert duplicate.status_code == 400
    assert "titre" in duplicate.data


def test_put_replaces_questions(api, admin, certification):
    api.force_authenticate(user=admin)
    created = api.post(URL, exam_payload(certification), format="json")
    exam_id = created.data["id"]

    new_payload = exam_payload(certification)
    new_payload["titre"] = "Examen modifié"
    new_payload["questions"] = [
        {
            "texte": "Nouvelle unique question ?",
            "theme": "Nouveau thème",
            "explication": "",
            "options": [
                {"texte": "Oui", "est_correcte": True},
                {"texte": "Non", "est_correcte": False},
            ],
        }
    ]
    response = api.put(f"{URL}{exam_id}/", new_payload, format="json")
    assert response.status_code == 200
    assert response.data["titre"] == "Examen modifié"
    assert response.data["nb_questions"] == 1
    assert Question.objects.filter(exam_id=exam_id).count() == 1


def test_patch_not_allowed(api, admin, certification):
    api.force_authenticate(user=admin)
    created = api.post(URL, exam_payload(certification), format="json")
    response = api.patch(
        f"{URL}{created.data['id']}/", {"titre": "X"}, format="json"
    )
    assert response.status_code == 405


def test_delete_exam(api, admin, certification):
    api.force_authenticate(user=admin)
    created = api.post(URL, exam_payload(certification), format="json")
    response = api.delete(f"{URL}{created.data['id']}/")
    assert response.status_code == 204
    assert MockExam.objects.count() == 0


def test_student_forbidden(api, student, certification):
    api.force_authenticate(user=student)
    assert api.get(URL).status_code == 403
    assert api.post(URL, exam_payload(certification), format="json").status_code == 403
