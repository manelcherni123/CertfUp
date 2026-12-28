"""US15/US16 — demandes de passage d'examen officiel."""

from datetime import timedelta

import pytest
from django.utils import timezone

from exam_requests.models import DemandeExamen
from journey.models import ParcoursCertification

pytestmark = pytest.mark.django_db
URL = "/api/v1/me/demandes-examen/"


@pytest.fixture
def enrolled(student, certification):
    return ParcoursCertification.objects.create(student=student, certification=certification)


def future(days=30):
    return (timezone.localdate() + timedelta(days=days)).isoformat()


def test_create_request_with_reference(api, student, certification, enrolled):
    api.force_authenticate(user=student)
    eligible = api.get(f"{URL}eligibilite/").data
    assert [e["certification"]["id"] for e in eligible] == [certification.id]
    response = api.post(URL, {"certification_id": certification.id, "date_souhaitee": future(),
                              "informations_complementaires": "  Session du matin.  "},
                        format="json")
    assert response.status_code == 201
    data = response.data
    year = timezone.now().year
    assert data["reference"] == f"DEM-{year}-{data['id']:05d}"
    assert data["statut"] == "soumise" and data["statut_label"] == "Soumise"
    assert data["informations_complementaires"] == "Session du matin."
    assert data["code_certification"] == certification.code
    assert [h["nouveau_statut"] for h in data["historique"]] == ["soumise"]
    listing = api.get(URL).data
    assert len(listing["results"]) == 1
    assert {s["value"] for s in listing["statuts"]} == {
        "soumise", "en_attente", "en_cours_traitement", "acceptee", "refusee"}
    assert api.get(f"{URL}eligibilite/").data == []


def test_request_rules(api, student, certification, make_certification, enrolled):
    api.force_authenticate(user=student)
    not_started = make_certification()
    r = api.post(URL, {"certification_id": not_started.id}, format="json")
    assert r.status_code == 400 and "certification_id" in r.data
    past = api.post(URL, {"certification_id": certification.id,
                          "date_souhaitee": timezone.localdate().isoformat()}, format="json")
    assert past.status_code == 400 and "date_souhaitee" in past.data
    ok = api.post(URL, {"certification_id": certification.id}, format="json")
    assert ok.status_code == 201
    dup = api.post(URL, {"certification_id": certification.id}, format="json")
    assert dup.status_code == 409
    enrolled.statut = "obtenue"
    enrolled.save()


def test_status_is_real_not_simulated(api, student, certification, enrolled):
    api.force_authenticate(user=student)
    created = api.post(URL, {"certification_id": certification.id}, format="json").data
    # The student cannot change the status (no write endpoint for it).
    assert api.patch(f"{URL}{created['id']}/", {"statut": "acceptee"},
                     format="json").status_code == 405
    # A status changed by the administration (Sprint 3) is displayed as is.
    DemandeExamen.objects.filter(pk=created["id"]).update(statut="en_cours_traitement")
    detail = api.get(f"{URL}{created['id']}/").data
    assert detail["statut"] == "en_cours_traitement"
    assert detail["statut_label"] == "En cours de traitement"


def test_requests_are_private(api, student, certification, enrolled):
    api.force_authenticate(user=student)
    created = api.post(URL, {"certification_id": certification.id}, format="json").data
    other = student.__class__.objects.create_user(email="w@certiup.tn", password="MotDePasse123!",
                                                  first_name="W", last_name="W")
    api.force_authenticate(user=other)
    assert api.get(URL).data["results"] == []
    assert api.get(f"{URL}{created['id']}/").status_code == 404


def test_admin_forbidden(api, admin):
    api.force_authenticate(user=admin)
    assert api.get(URL).status_code == 403


def test_filter_requests_by_statut(api, student, admin, certification, enrolled):
    api.force_authenticate(user=student)
    created = api.post(URL, {"certification_id": certification.id}, format="json").data
    DemandeExamen.objects.filter(pk=created["id"]).update(statut="en_attente")

    student_list = api.get(URL, {"statut": "en_attente"}).data
    assert [d["id"] for d in student_list["results"]] == [created["id"]]
    assert api.get(URL, {"statut": "soumise"}).data["results"] == []

    api.force_authenticate(user=admin)
    admin_url = "/api/v1/admin/demandes-examen/"
    admin_list = api.get(admin_url, {"statut": "en_attente"}).data
    assert admin_list["count"] == 1
    assert [d["id"] for d in admin_list["results"]] == [created["id"]]
    assert api.get(admin_url, {"statut": "refusee"}).data["results"] == []
    assert api.get(admin_url).data["count"] == 1
