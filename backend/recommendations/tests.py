from datetime import date

import pytest

from recommendations.models import RevisionTask

pytestmark = pytest.mark.django_db

LIST_URL = "/api/v1/me/taches-revision/"


def detail_url(pk):
    return f"/api/v1/me/taches-revision/{pk}/"


def make_task(student, **overrides):
    defaults = {
        "titre": "Réviser les concepts cloud",
        "description": "Lire le chapitre 1.",
        "date_prevue": date(2026, 1, 15),
        "position": 1,
    }
    defaults.update(overrides)
    return RevisionTask.objects.create(student=student, **defaults)


def test_student_lists_own_tasks(api, student, certification):
    make_task(student, certification=certification)
    make_task(student, titre="Deuxième tâche", date_prevue=date(2026, 1, 16))
    api.force_authenticate(user=student)
    response = api.get(LIST_URL)
    assert response.status_code == 200
    assert len(response.data) == 2
    first = response.data[0]
    assert first["titre"] == "Réviser les concepts cloud"
    assert first["est_terminee"] is False
    assert first["certification"]["id"] == certification.id


def test_student_cannot_see_other_student_tasks(api, student, other_student):
    make_task(other_student, titre="Tâche privée")
    api.force_authenticate(user=student)
    response = api.get(LIST_URL)
    assert response.status_code == 200
    assert response.data == []


def test_mark_task_completed_persists(api, student):
    task = make_task(student)
    api.force_authenticate(user=student)
    response = api.patch(detail_url(task.id), {"est_terminee": True}, format="json")
    assert response.status_code == 200
    assert response.data["est_terminee"] is True
    assert response.data["terminee_le"] is not None
    task.refresh_from_db()
    assert task.est_terminee is True
    assert task.terminee_le is not None


def test_mark_task_uncompleted_again(api, student):
    task = make_task(student, est_terminee=True)
    api.force_authenticate(user=student)
    response = api.patch(detail_url(task.id), {"est_terminee": False}, format="json")
    assert response.status_code == 200
    assert response.data["est_terminee"] is False
    task.refresh_from_db()
    assert task.est_terminee is False
    assert task.terminee_le is None


def test_patch_other_student_task_returns_404(api, student, other_student):
    task = make_task(other_student)
    api.force_authenticate(user=student)
    response = api.patch(detail_url(task.id), {"est_terminee": True}, format="json")
    assert response.status_code == 404


def test_patch_unknown_task_returns_404(api, student):
    api.force_authenticate(user=student)
    response = api.patch(detail_url(999999), {"est_terminee": True}, format="json")
    assert response.status_code == 404


def test_patch_requires_boolean(api, student):
    task = make_task(student)
    api.force_authenticate(user=student)
    response = api.patch(detail_url(task.id), {"est_terminee": "oui"}, format="json")
    assert response.status_code == 400


def test_patch_missing_field_returns_400(api, student):
    task = make_task(student)
    api.force_authenticate(user=student)
    response = api.patch(detail_url(task.id), {}, format="json")
    assert response.status_code == 400


def test_admin_forbidden(api, admin):
    api.force_authenticate(user=admin)
    assert api.get(LIST_URL).status_code == 403


def test_requires_authentication(api):
    assert api.get(LIST_URL).status_code == 401
