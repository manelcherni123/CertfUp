import pytest

from journey.models import JourneyItem

pytestmark = pytest.mark.django_db

URL = "/api/v1/me/parcours/"


def test_student_add_ok(api, student, certification):
    api.force_authenticate(user=student)
    response = api.post(URL, {"certification_id": certification.id}, format="json")
    assert response.status_code == 201
    assert response.data["statut"] == "en_cours"
    assert response.data["certification"]["id"] == certification.id


def test_student_add_duplicate_returns_409(api, student, certification):
    JourneyItem.objects.create(student=student, certification=certification)
    api.force_authenticate(user=student)
    response = api.post(URL, {"certification_id": certification.id}, format="json")
    assert response.status_code == 409
    assert "déjà" in response.data["detail"]


def test_student_add_inactive_returns_400(api, student, make_certification):
    inactive = make_certification(est_active=False)
    api.force_authenticate(user=student)
    response = api.post(URL, {"certification_id": inactive.id}, format="json")
    assert response.status_code == 400
    assert response.data["detail"] == "Cette certification n'est pas disponible."


def test_student_add_missing_certification_returns_400(api, student):
    api.force_authenticate(user=student)
    response = api.post(URL, {"certification_id": 999999}, format="json")
    assert response.status_code == 400
    assert response.data["detail"] == "Cette certification n'est pas disponible."


def test_admin_cannot_access_parcours(api, admin, certification):
    api.force_authenticate(user=admin)
    response = api.get(URL)
    assert response.status_code == 403
    response = api.post(URL, {"certification_id": certification.id}, format="json")
    assert response.status_code == 403


def test_list_returns_only_own_items(api, student, make_certification, admin):
    own = make_certification()
    other_student = student.__class__.objects.create_user(
        email="autre@certiup.tn",
        password="MotDePasse123!",
        first_name="Autre",
        last_name="Etudiant",
        niveau_etude="ing2",
        filiere="data_science",
    )
    JourneyItem.objects.create(student=student, certification=own)
    JourneyItem.objects.create(
        student=other_student, certification=make_certification()
    )
    api.force_authenticate(user=student)
    response = api.get(URL)
    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]["certification"]["id"] == own.id
