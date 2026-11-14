"""US06 — favoris : ajout, retrait, persistance, absence de doublons, confidentialité."""

import pytest

from favorites.models import Favori
from journey.models import ParcoursCertification

pytestmark = pytest.mark.django_db
URL = "/api/v1/me/favoris/"


def test_add_list_remove_favorite(api, student, certification):
    api.force_authenticate(user=student)
    added = api.post(URL, {"certification_id": certification.id}, format="json")
    assert added.status_code == 201
    assert added.data["certification"]["est_favori"] is True
    again = api.post(URL, {"certification_id": certification.id}, format="json")
    assert again.status_code == 200
    assert Favori.objects.filter(student=student).count() == 1
    listing = api.get(URL)
    assert listing.data["count"] == 1
    catalog = api.get(f"/api/v1/certifications/{certification.id}/")
    assert catalog.data["est_favori"] is True
    check = api.get(f"{URL}{certification.id}/")
    assert check.data["est_favori"] is True
    removed = api.delete(f"{URL}{certification.id}/")
    assert removed.status_code == 204
    assert api.get(URL).data["count"] == 0
    assert api.delete(f"{URL}{certification.id}/").status_code == 404


def test_cannot_favorite_inactive(api, student, make_certification):
    inactive = make_certification(est_active=False)
    api.force_authenticate(user=student)
    response = api.post(URL, {"certification_id": inactive.id}, format="json")
    assert response.status_code == 400


def test_favorites_are_private(api, student, make_certification):
    other = student.__class__.objects.create_user(email="o@certiup.tn", password="MotDePasse123!",
                                                  first_name="O", last_name="O")
    cert = make_certification()
    Favori.objects.create(student=other, certification=cert)
    api.force_authenticate(user=student)
    assert api.get(URL).data["count"] == 0
    assert api.delete(f"{URL}{cert.id}/").status_code == 404
    assert Favori.objects.filter(student=other).count() == 1


def test_admin_has_no_favorites(api, admin, certification):
    api.force_authenticate(user=admin)
    assert api.get(URL).status_code == 403


def test_starting_does_not_remove_favorite(api, student, certification):
    Favori.objects.create(student=student, certification=certification)
    api.force_authenticate(user=student)
    response = api.post("/api/v1/me/parcours/", {"certification_id": certification.id},
                        format="json")
    assert response.status_code == 201
    assert ParcoursCertification.objects.filter(student=student).count() == 1
    assert Favori.objects.filter(student=student, certification=certification).exists()
