import pytest

from journey.models import ExamRequest, JourneyItem

pytestmark = pytest.mark.django_db

URL = "/api/v1/me/parcours/"

# US15 / US16 — exam requests.
REQ_URL = "/api/v1/me/demandes-examen/"
ADMIN_REQ_URL = "/api/v1/admin/demandes-examen/"


def req_detail(pk):
    return f"/api/v1/me/demandes-examen/{pk}/"


def admin_req_detail(pk):
    return f"/api/v1/admin/demandes-examen/{pk}/"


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


# ---------------------------------------------------------------------------
# US16 — Create an exam request
# ---------------------------------------------------------------------------


def test_student_creates_request(api, student, certification):
    api.force_authenticate(user=student)
    response = api.post(
        REQ_URL, {"certification_id": certification.id, "message": "Motivé."}, format="json"
    )
    assert response.status_code == 201
    assert response.data["statut"] == "en_attente"
    assert response.data["statut_label"] == "En attente"
    assert response.data["certification"]["id"] == certification.id
    created = ExamRequest.objects.get(pk=response.data["id"])
    assert created.student_id == student.id
    assert created.message == "Motivé."


def test_request_is_associated_with_authenticated_user(api, student, other_student, certification):
    api.force_authenticate(user=student)
    response = api.post(
        REQ_URL,
        {"certification_id": certification.id, "student": other_student.id},
        format="json",
    )
    assert response.status_code == 201
    created = ExamRequest.objects.get(pk=response.data["id"])
    assert created.student_id == student.id


def test_student_cannot_self_assign_status(api, student, certification):
    api.force_authenticate(user=student)
    response = api.post(
        REQ_URL,
        {"certification_id": certification.id, "statut": "acceptee"},
        format="json",
    )
    assert response.status_code == 201
    created = ExamRequest.objects.get(pk=response.data["id"])
    assert created.statut == "en_attente"


def test_create_request_unknown_certification_returns_400(api, student):
    api.force_authenticate(user=student)
    response = api.post(REQ_URL, {"certification_id": 999999}, format="json")
    assert response.status_code == 400


def test_create_request_inactive_certification_returns_400(api, student, make_certification):
    inactive = make_certification(est_active=False)
    api.force_authenticate(user=student)
    response = api.post(REQ_URL, {"certification_id": inactive.id}, format="json")
    assert response.status_code == 400


def test_duplicate_pending_request_returns_409(api, student, certification):
    ExamRequest.objects.create(student=student, certification=certification)
    api.force_authenticate(user=student)
    response = api.post(REQ_URL, {"certification_id": certification.id}, format="json")
    assert response.status_code == 409


def test_can_reapply_after_refusal(api, student, certification):
    ExamRequest.objects.create(
        student=student, certification=certification, statut="refusee"
    )
    api.force_authenticate(user=student)
    response = api.post(REQ_URL, {"certification_id": certification.id}, format="json")
    assert response.status_code == 201


def test_create_request_requires_auth(api, certification):
    response = api.post(REQ_URL, {"certification_id": certification.id}, format="json")
    assert response.status_code == 401


def test_admin_cannot_create_student_request(api, admin, certification):
    api.force_authenticate(user=admin)
    response = api.post(REQ_URL, {"certification_id": certification.id}, format="json")
    assert response.status_code == 403


# ---------------------------------------------------------------------------
# US15 — Track exam requests
# ---------------------------------------------------------------------------


def test_student_lists_only_own_requests(api, student, other_student, certification, make_certification):
    mine = ExamRequest.objects.create(student=student, certification=certification)
    ExamRequest.objects.create(
        student=other_student, certification=make_certification()
    )
    api.force_authenticate(user=student)
    response = api.get(REQ_URL)
    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]["id"] == mine.id
    assert response.data[0]["statut"] == "en_attente"


def test_student_request_detail_ok(api, student, certification):
    request = ExamRequest.objects.create(student=student, certification=certification)
    api.force_authenticate(user=student)
    response = api.get(req_detail(request.id))
    assert response.status_code == 200
    assert response.data["certification"]["code"] == certification.code


def test_student_cannot_open_other_student_request(api, student, other_student, certification):
    request = ExamRequest.objects.create(student=other_student, certification=certification)
    api.force_authenticate(user=student)
    assert api.get(req_detail(request.id)).status_code == 404


def test_request_detail_unknown_returns_404(api, student):
    api.force_authenticate(user=student)
    assert api.get(req_detail(999999)).status_code == 404


# ---------------------------------------------------------------------------
# Administrator lifecycle
# ---------------------------------------------------------------------------


def test_admin_lists_all_requests(api, admin, student, other_student, certification, make_certification):
    ExamRequest.objects.create(student=student, certification=certification)
    ExamRequest.objects.create(student=other_student, certification=make_certification())
    api.force_authenticate(user=admin)
    response = api.get(ADMIN_REQ_URL)
    assert response.status_code == 200
    assert len(response.data) == 2


def test_admin_accepts_request_sets_decision_date(api, admin, student, certification):
    request = ExamRequest.objects.create(student=student, certification=certification)
    api.force_authenticate(user=admin)
    response = api.patch(
        admin_req_detail(request.id),
        {"statut": "acceptee", "motif_decision": "Dossier complet."},
        format="json",
    )
    assert response.status_code == 200
    assert response.data["statut"] == "acceptee"
    request.refresh_from_db()
    assert request.statut == "acceptee"
    assert request.decide_le is not None
    assert request.motif_decision == "Dossier complet."


def test_admin_rejects_request(api, admin, student, certification):
    request = ExamRequest.objects.create(student=student, certification=certification)
    api.force_authenticate(user=admin)
    response = api.patch(admin_req_detail(request.id), {"statut": "refusee"}, format="json")
    assert response.status_code == 200
    assert response.data["statut"] == "refusee"


def test_admin_update_invalid_status_returns_400(api, admin, student, certification):
    request = ExamRequest.objects.create(student=student, certification=certification)
    api.force_authenticate(user=admin)
    response = api.patch(admin_req_detail(request.id), {"statut": "inconnu"}, format="json")
    assert response.status_code == 400


def test_student_cannot_use_admin_endpoints(api, student, certification):
    request = ExamRequest.objects.create(student=student, certification=certification)
    api.force_authenticate(user=student)
    assert api.get(ADMIN_REQ_URL).status_code == 403
    assert api.patch(admin_req_detail(request.id), {"statut": "acceptee"}, format="json").status_code == 403
