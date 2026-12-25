"""US08/US09 — moteur de recommandation basé sur le contenu."""

import pytest

from accounts.models import User
from catalog.models import Certification
from catalog.services import import_tekup_catalog
from favorites.models import Favori
from journey.models import ParcoursCertification
from recommendations.models import Recommandation

pytestmark = pytest.mark.django_db
URL = "/api/v1/me/recommandations/"


@pytest.fixture
def catalog(db):
    import_tekup_catalog()


def make_student(**fields):
    base = {"email": "reco@certiup.tn", "password": "MotDePasse123!", "first_name": "R",
            "last_name": "S"}
    base.update(fields)
    return User.objects.create_user(**base)


def codes(response):
    return [item["certification"]["code"] for item in response.data["results"]]


def domains(response):
    return [item["certification"]["domaine"] for item in response.data["results"]]


def test_interests_drive_recommendations(api, catalog):
    user = make_student(niveau_etude="ing1", filiere="genie_logiciel", centres_interet="cloud",
                        objectifs_carriere="Administrer des infrastructures cloud.")
    api.force_authenticate(user=user)
    response = api.get(URL)
    assert response.status_code == 200 and response.data["statut"] == "ok"
    top = domains(response)[:5]
    assert top.count("cloud") >= 4
    first = response.data["results"][0]
    assert 0 < first["score"] <= 1 and first["score_pourcentage"] == round(first["score"] * 100)
    assert first["explication"]
    assert set(first["details"]["composantes"]) == set(first["details"]["poids"])
    scores = [r["score"] for r in response.data["results"]]
    assert scores == sorted(scores, reverse=True)


def test_objectives_change_ranking(api, catalog):
    user = make_student(niveau_etude="ing3", filiere="genie_logiciel", centres_interet="securite",
                        objectifs_carriere="Devenir pentester : tests d'intrusion, hacking "
                                           "éthique et sécurité offensive red team.")
    api.force_authenticate(user=user)
    response = api.get(URL)
    top = response.data["results"][:5]
    assert all(r["certification"]["domaine"] == "securite" for r in top)
    sous = [Certification.objects.get(pk=r["certification"]["id"]).sous_domaine for r in top]
    assert sous.count("Sécurité offensive (Red Team)") >= 3


def test_excludes_started_and_obtained(api, catalog):
    user = make_student(niveau_etude="ing2", filiere="data_science", centres_interet="ia_data",
                        objectifs_carriere="Data scientist")
    api.force_authenticate(user=user)
    first_codes = codes(api.get(URL))
    started = Certification.objects.get(code=first_codes[0])
    obtained = Certification.objects.get(code=first_codes[1])
    ParcoursCertification.objects.create(student=user, certification=started)
    ParcoursCertification.objects.create(student=user, certification=obtained, statut="obtenue")
    response = api.get(URL)
    assert response.data["recalculees"] is True  # inputs changed -> recomputed
    assert started.code not in codes(response) and obtained.code not in codes(response)
    assert len(codes(response)) == len(set(codes(response)))


def test_favorites_are_taken_into_account(api, catalog):
    user = make_student(niveau_etude="ing2", filiere="genie_logiciel",
                        centres_interet="developpement",
                        objectifs_carriere="Développeur logiciel")
    api.force_authenticate(user=user)
    before = {r["certification"]["code"]: r["score"] for r in api.get(URL).data["results"]}
    pcap = Certification.objects.get(code="PCAP")
    Favori.objects.create(student=user, certification=pcap)
    after = api.get(URL).data["results"]
    entry = next(r for r in after if r["certification"]["code"] == "PCAP")
    assert entry["details"]["est_favori"] is True
    assert entry["details"]["composantes"]["favoris"] == 1.0
    assert entry["score"] > before.get("PCAP", 0)


def test_incomplete_profile_returns_no_fake_results(api, catalog):
    user = make_student()
    api.force_authenticate(user=user)
    response = api.get(URL)
    assert response.data["statut"] == "profil_incomplet"
    assert response.data["results"] == []
    champs = {m["champ"] for m in response.data["profil_manquants"]}
    assert {"centres_interet", "objectifs_carriere", "niveau_etude", "filiere"} == champs
    assert not Recommandation.objects.filter(student=user).exists()


def test_partial_profile_lists_missing_fields(api, catalog):
    user = make_student(centres_interet="reseaux")
    api.force_authenticate(user=user)
    response = api.get(URL)
    assert response.data["statut"] == "ok"
    assert {m["champ"] for m in response.data["profil_manquants"]} == {
        "objectifs_carriere", "niveau_etude", "filiere"}
    assert domains(response)[0] in ("reseaux", "telecom")


def test_recompute_on_profile_change_and_force(api, catalog):
    user = make_student(niveau_etude="ing1", filiere="telecom", centres_interet="telecom",
                        objectifs_carriere="Ingénieur télécom")
    api.force_authenticate(user=user)
    api.get(URL)
    assert api.get(URL).data["recalculees"] is False
    api.patch("/api/v1/auth/me/", {"centres_interet": ["gestion_projet"],
                                   "objectifs_carriere": "Scrum master agile"}, format="json")
    response = api.get(URL)
    assert response.data["recalculees"] is True
    assert domains(response)[0] == "gestion_projet"
    assert api.post(URL).data["recalculees"] is True


def test_retired_and_inactive_never_recommended(api, catalog):
    user = make_student(niveau_etude="ing1", filiere="data_science", centres_interet="ia_data",
                        objectifs_carriere="Intelligence artificielle sur Azure")
    api.force_authenticate(user=user)
    assert "AI-900" not in codes(api.get(URL))


def test_reserved_to_students(api, admin):
    api.force_authenticate(user=admin)
    assert api.get(URL).status_code == 403
