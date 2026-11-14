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
def other_student(db):
    return User.objects.create_user(
        email="autre@certiup.tn",
        password=STUDENT_PASSWORD,
        first_name="Autre",
        last_name="Etudiant",
        niveau_etude="ing2",
        filiere="data_science",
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
            "prix": 0,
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


@pytest.fixture
def make_mock_exam(db):
    """Create a mock exam with ``nb_questions`` questions.

    Each question has three options; the first one is the correct answer.
    Returns a helper that yields the created ``MockExam``.
    """
    from exams.models import MockExam, Option, Question

    counter = {"n": 0}

    def _make(certification, nb_questions=2, note_reussite=70, **kwargs):
        counter["n"] += 1
        exam = MockExam.objects.create(
            certification=certification,
            titre=kwargs.pop("titre", f"Examen blanc {counter['n']}"),
            duree_minutes=kwargs.pop("duree_minutes", 30),
            note_reussite=note_reussite,
        )
        for position in range(1, nb_questions + 1):
            question = Question.objects.create(
                exam=exam,
                texte=f"Question {position} ?",
                theme="Thème",
                explication=f"Explication {position}.",
                position=position,
            )
            for option_position in range(1, 4):
                Option.objects.create(
                    question=question,
                    texte=f"Q{position} option {option_position}",
                    est_correcte=(option_position == 1),
                    position=option_position,
                )
        return exam

    return _make
