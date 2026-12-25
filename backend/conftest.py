import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from accounts.models import User
from catalog.models import Certification

ADMIN_PASSWORD = "MotDePasse123!"
STUDENT_PASSWORD = "MotDePasse123!"


@pytest.fixture(autouse=True)
def _clear_cache():
    """Reset the cache so the login throttle never leaks across tests."""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture(autouse=True)
def _no_network_for_guides(monkeypatch):
    """Les tests ne doivent jamais appeler un site externe."""
    from catalog import plan_extractor

    def _offline(url):
        raise plan_extractor.PlanExtractionError("réseau désactivé en test", "reseau")

    monkeypatch.setattr(plan_extractor, "fetch_guide_text", _offline)


@pytest.fixture
def api():
    return APIClient()


@pytest.fixture
def student(db):
    return User.objects.create_user(
        email="etudiant@certiup.tn",
        password=STUDENT_PASSWORD,
        first_name="Amine",
        last_name="Ben Salah",
        niveau_etude="ing1",
        filiere="genie_logiciel",
        centres_interet="cloud,ia_data",
    )


@pytest.fixture
def admin(db):
    return User.objects.create_superuser(
        email="admin@certiup.tn",
        password=ADMIN_PASSWORD,
        first_name="Sami",
        last_name="Responsable",
    )


@pytest.fixture
def auth_api(api):
    def _authenticate(user):
        api.force_authenticate(user=user)
        return api

    return _authenticate


@pytest.fixture
def make_certification(db):
    counter = {"n": 0}

    def _make(**kwargs):
        counter["n"] += 1
        defaults = {
            "code": f"CERT-{counter['n']:03d}",
            "nom": f"Certification {counter['n']}",
            "fournisseur": "Fournisseur",
            "domaine": "cloud",
            "niveau": "debutant",
            "description": "Une description.",
            "competences": "Compétence A\nCompétence B",
            "prerequis": "Aucun",
            "debouches": "Débouché A",
            "duree_preparation_heures": 20,
            "valeur_indicative": None,
            "incluse_bourse": False,
            "est_active": True,
        }
        defaults.update(kwargs)
        return Certification.objects.create(**defaults)

    return _make


@pytest.fixture
def certification(make_certification):
    return make_certification(
        code="AZ-900",
        nom="Microsoft Azure Fundamentals",
        fournisseur="Microsoft",
        domaine="cloud",
        niveau="debutant",
        incluse_bourse=True,
    )
