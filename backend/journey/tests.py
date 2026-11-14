import pytest

from journey.models import ParcoursCertification as JourneyItem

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


def test_patch_statut_ok(api, student, certification):
    item = JourneyItem.objects.create(student=student, certification=certification)
    api.force_authenticate(user=student)
    response = api.patch(f"{URL}{item.id}/", {"statut": "obtenue"}, format="json")
    assert response.status_code == 200
    assert response.data["statut"] == "obtenue"
    assert response.data["statut_label"] == "Obtenue"


def test_patch_invalid_statut(api, student, certification):
    item = JourneyItem.objects.create(student=student, certification=certification)
    api.force_authenticate(user=student)
    response = api.patch(f"{URL}{item.id}/", {"statut": "en_attente"}, format="json")
    assert response.status_code == 400
    assert "Statut invalide" in response.data["detail"]


def test_patch_other_student_item_returns_404(api, student, make_certification):
    other = student.__class__.objects.create_user(
        email="tiers@certiup.tn",
        password="MotDePasse123!",
        first_name="Tiers",
        last_name="Etudiant",
        niveau_etude="ing1",
        filiere="genie_logiciel",
    )
    item = JourneyItem.objects.create(
        student=other, certification=make_certification()
    )
    api.force_authenticate(user=student)
    response = api.patch(f"{URL}{item.id}/", {"statut": "abandonnee"}, format="json")
    assert response.status_code == 404


def test_delete_item_ok(api, student, certification):
    item = JourneyItem.objects.create(student=student, certification=certification)
    api.force_authenticate(user=student)
    response = api.delete(f"{URL}{item.id}/")
    assert response.status_code == 204
    assert not JourneyItem.objects.filter(pk=item.pk).exists()


def test_delete_other_student_item_returns_404(api, student, make_certification):
    other = student.__class__.objects.create_user(
        email="tiers2@certiup.tn",
        password="MotDePasse123!",
        first_name="Tiers",
        last_name="Deux",
        niveau_etude="ing1",
        filiere="telecom",
    )
    item = JourneyItem.objects.create(
        student=other, certification=make_certification()
    )
    api.force_authenticate(user=student)
    response = api.delete(f"{URL}{item.id}/")
    assert response.status_code == 404


def test_retired_certification_cannot_be_started(api, student, make_certification):
    retired = make_certification(statut_editeur="retiree")
    api.force_authenticate(user=student)
    response = api.post(URL, {"certification_id": retired.id}, format="json")
    assert response.status_code == 400
    assert response.data["code"] == "retiree"
