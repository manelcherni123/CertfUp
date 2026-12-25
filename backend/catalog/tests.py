import pytest

pytestmark = pytest.mark.django_db

LIST_URL = "/api/v1/certifications/"


def detail_url(pk):
    return f"/api/v1/certifications/{pk}/"


def test_student_cannot_create_certification(api, student):
    api.force_authenticate(user=student)
    response = api.post(LIST_URL, {"code": "X", "nom": "X"}, format="json")
    assert response.status_code == 403


def test_admin_can_create_certification(api, admin):
    api.force_authenticate(user=admin)
    payload = {
        "code": "AZ-900",
        "nom": "Microsoft Azure Fundamentals",
        "fournisseur": "Microsoft",
        "domaine": "cloud",
        "niveau": "debutant",
        "description": "Fondamentaux du cloud Azure.",
        "competences": ["Concepts cloud", "Services Azure"],
        "prerequis": ["Aucun"],
        "debouches": ["Administrateur cloud"],
        "duree_preparation_heures": 20,
        "duree_examen_minutes": 45,
        "valeur_indicative": "0.00",
        "devise": "USD",
        "incluse_bourse": True,
    }
    response = api.post(LIST_URL, payload, format="json")
    assert response.status_code == 201
    assert response.data["competences"] == ["Concepts cloud", "Services Azure"]
    assert response.data["est_active"] is True


def test_admin_create_rejects_duplicate_code(api, admin, certification):
    api.force_authenticate(user=admin)
    payload = {
        "code": certification.code,
        "nom": "Autre",
        "fournisseur": "Microsoft",
        "domaine": "cloud",
        "niveau": "debutant",
        "description": "Desc",
        "competences": ["A"],
        "duree_preparation_heures": 10,
        "valeur_indicative": "0.00",
        "devise": "USD",
    }
    response = api.post(LIST_URL, payload, format="json")
    assert response.status_code == 400
    assert "code" in response.data


def test_admin_create_rejects_negative_price(api, admin):
    api.force_authenticate(user=admin)
    payload = {
        "code": "NEG-1",
        "nom": "X",
        "fournisseur": "X",
        "domaine": "cloud",
        "niveau": "debutant",
        "description": "Desc",
        "competences": ["A"],
        "duree_preparation_heures": 10,
        "valeur_indicative": "-5.00",
        "devise": "USD",
    }
    response = api.post(LIST_URL, payload, format="json")
    assert response.status_code == 400
    assert "valeur_indicative" in response.data


def test_pagination(api, student, make_certification):
    for _ in range(15):
        make_certification()
    api.force_authenticate(user=student)
    response = api.get(LIST_URL)
    assert response.status_code == 200
    assert response.data["count"] == 15
    assert len(response.data["results"]) == 12


def test_filter_domaine(api, student, make_certification):
    make_certification(domaine="cloud")
    make_certification(domaine="securite")
    api.force_authenticate(user=student)
    response = api.get(LIST_URL, {"domaine": "securite"})
    assert response.data["count"] == 1
    assert response.data["results"][0]["domaine"] == "securite"


def test_filter_niveau(api, student, make_certification):
    make_certification(niveau="debutant")
    make_certification(niveau="avance")
    api.force_authenticate(user=student)
    response = api.get(LIST_URL, {"niveau": "avance"})
    assert response.data["count"] == 1


def test_filter_fournisseur(api, student, make_certification):
    make_certification(fournisseur="Microsoft")
    make_certification(fournisseur="Cisco")
    api.force_authenticate(user=student)
    response = api.get(LIST_URL, {"fournisseur": "cisco"})
    assert response.data["count"] == 1
    assert response.data["results"][0]["fournisseur"] == "Cisco"


def test_filter_incluse_bourse(api, student, make_certification):
    make_certification(incluse_bourse=True)
    make_certification(incluse_bourse=False)
    api.force_authenticate(user=student)
    response = api.get(LIST_URL, {"incluse_bourse": "true"})
    assert response.data["count"] == 1
    assert response.data["results"][0]["incluse_bourse"] is True


def test_search_matches_nom_code_fournisseur(api, student, make_certification):
    make_certification(nom="Azure Fundamentals", code="AZ-900", fournisseur="Microsoft")
    make_certification(nom="CCNA", code="CCNA-1", fournisseur="Cisco")
    api.force_authenticate(user=student)
    response = api.get(LIST_URL, {"search": "azure"})
    assert response.data["count"] == 1
    response = api.get(LIST_URL, {"search": "cisco"})
    assert response.data["count"] == 1


def test_student_sees_only_active(api, student, make_certification):
    make_certification(est_active=True)
    make_certification(est_active=False)
    api.force_authenticate(user=student)
    response = api.get(LIST_URL)
    assert response.data["count"] == 1


def test_admin_sees_all_with_statut_filter(api, admin, make_certification):
    make_certification(est_active=True)
    inactive = make_certification(est_active=False)
    api.force_authenticate(user=admin)

    all_response = api.get(LIST_URL)
    assert all_response.data["count"] == 2

    inactive_response = api.get(LIST_URL, {"statut": "inactif"})
    assert inactive_response.data["count"] == 1
    assert inactive_response.data["results"][0]["id"] == inactive.id

    active_response = api.get(LIST_URL, {"statut": "actif"})
    assert active_response.data["count"] == 1


def test_student_inactive_detail_returns_404(api, student, make_certification):
    inactive = make_certification(est_active=False)
    api.force_authenticate(user=student)
    response = api.get(detail_url(inactive.id))
    assert response.status_code == 404


def test_admin_can_deactivate_and_reactivate(api, admin, certification):
    api.force_authenticate(user=admin)
    response = api.post(f"/api/v1/certifications/{certification.id}/desactiver/")
    assert response.status_code == 200
    assert response.data["est_active"] is False

    response = api.post(f"/api/v1/certifications/{certification.id}/activer/")
    assert response.status_code == 200
    assert response.data["est_active"] is True


def test_delete_not_allowed(api, admin, certification):
    api.force_authenticate(user=admin)
    response = api.delete(detail_url(certification.id))
    assert response.status_code == 405


def test_options_endpoint(api, student, make_certification):
    make_certification(fournisseur="Microsoft")
    make_certification(fournisseur="Cisco")
    api.force_authenticate(user=student)
    response = api.get(f"{LIST_URL}options/")
    assert response.status_code == 200
    assert len(response.data["domaines"]) == 12
    assert len(response.data["niveaux"]) == 3
    assert set(response.data["fournisseurs"]) == {"Microsoft", "Cisco"}


def test_detail_exposes_lists(api, student, certification):
    api.force_authenticate(user=student)
    response = api.get(detail_url(certification.id))
    assert response.status_code == 200
    assert response.data["competences"] == ["Compétence A", "Compétence B"]
    assert response.data["prerequis"] == ["Aucun"]
    assert "description" in response.data
