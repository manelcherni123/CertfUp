"""F25 — fils de discussion par certification."""

import pytest

from journey.models import ParcoursCertification

pytestmark = pytest.mark.django_db
URL = "/api/v1/certifications/{}/messages/"
CANAUX_URL = "/api/v1/me/discussions/"


@pytest.fixture
def enrolled(student, certification):
    return ParcoursCertification.objects.create(student=student, certification=certification)


def test_messages_and_channels(api, student, admin, certification, enrolled):
    api.force_authenticate(user=student)
    initial = api.get(CANAUX_URL).data["results"]
    assert len(initial) == 1 and initial[0]["last_message"] is None

    created = api.post(URL.format(certification.id), {"contenu": "Bonjour à tous"}, format="json")
    assert created.status_code == 201
    assert created.data["est_moi"] is True
    assert api.get(URL.format(certification.id)).data["results"][0]["contenu"] == "Bonjour à tous"

    api.force_authenticate(user=admin)
    reply = api.post(URL.format(certification.id), {"contenu": "Bienvenue", "reponse_a": created.data["id"]},
                     format="json")
    assert reply.status_code == 201
    assert reply.data["citation"]["id"] == created.data["id"]

    api.force_authenticate(user=student)
    channels = api.get(CANAUX_URL).data["results"]
    assert len(channels) == 1
    assert channels[0]["certification"]["id"] == certification.id
    assert channels[0]["last_message"]["contenu"] == "Bienvenue"
    assert channels[0]["last_message"]["auteur_nom"] == admin.full_name
    assert channels[0]["last_message"]["est_moi"] is False


def test_message_validation(api, student, certification, enrolled):
    api.force_authenticate(user=student)
    assert api.post(URL.format(certification.id), {"contenu": "   "}, format="json").status_code == 400
    assert api.post(URL.format(certification.id), {"contenu": "x" * 2001}, format="json").status_code == 400
