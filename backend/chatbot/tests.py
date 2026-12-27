import pytest

from ai_engine import llm
from chatbot.models import FAQ
from exam_requests.models import DemandeExamen

URL = "/api/v1/me/chatbot/"


@pytest.fixture
def ia(monkeypatch):
    appels = []

    def faux(system, user, **kwargs):
        appels.append(user)
        return "Réponse IA"

    monkeypatch.setattr(llm, "chat_text", faux)
    return appels


def ask(client, question, **extra):
    return client.post(URL, {"question": question, **extra}, format="json")


def test_fiche_et_faq_envoyees_a_l_ia(auth_api, student, certification, ia):
    FAQ.objects.create(question="Où est l'administration ?", reponse="Bureau test")
    r = ask(auth_api(student), "AZ-900 est-elle dans la bourse ?")
    assert r.data["reponse"] == "Réponse IA"
    assert "incluse dans la bourse : Oui" in ia[0] and "Bureau test" in ia[0]


def test_question_de_suivi(auth_api, student, certification, ia):
    ask(auth_api(student), "Et elle est disponible ?", precedente="Parle-moi de AZ-900")
    assert "code AZ-900" in ia[0]


def test_statut_sans_ia_et_seulement_les_siennes(auth_api, student, admin, certification, ia):
    DemandeExamen.objects.create(student=student, certification=certification, code_certification="AZ-900",
                                 statut="acceptee", reference="A", commentaire_administration="Bravo")
    DemandeExamen.objects.create(student=admin, certification=certification, code_certification="AZ-900",
                                 reference="B", commentaire_administration="SECRET")
    r = ask(auth_api(student), "Est-ce que ma demande est traitée ?")
    assert "Acceptée" in r.data["reponse"] and "Bravo" in r.data["reponse"]
    assert "SECRET" not in r.data["reponse"] and ia == []


def test_sans_cle(auth_api, student, certification, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    r = ask(auth_api(student), "AZ-900 est disponible ?")
    assert r.status_code == 200 and "indisponible" in r.data["reponse"]


def test_acces_et_validation(api, auth_api, student, admin, db):
    assert ask(api, "x").status_code == 401
    assert ask(auth_api(admin), "x").status_code == 403
    assert ask(auth_api(student), "").status_code == 400
    assert ask(auth_api(student), "a" * 501).status_code == 400


def test_salutation_et_aide_sans_appel_ia(auth_api, student, ia):
    r = ask(auth_api(student), "Bonjour !")
    assert r.status_code == 200 and "Bonjour" in r.data["reponse"] and ia == []
    r = ask(auth_api(student), "Que peux-tu faire ?")
    assert "TEK-UP" in r.data["reponse"] and ia == []


def test_contexte_tekup_et_historique_envoyes(auth_api, student, certification, ia):
    r = ask(auth_api(student), "Quelles sont les filières à TEK-UP ?",
            historique=[{"question": "Bonjour", "reponse": "Bonjour !"}])
    assert r.status_code == 200 and "Génie logiciel" in ia[0] and "HISTORIQUE" in ia[0]


def test_stream_progressif(auth_api, student, certification, monkeypatch):
    monkeypatch.setattr(llm, "chat_text_stream", lambda *a, **kw: iter(["Oui, ", "AZ-900 ", "est incluse."]))
    stream = auth_api(student).post(URL + "stream/", {"question": "AZ-900 et bourse ?"}, format="json")
    assert stream.status_code == 200
    assert b"".join(stream.streaming_content) == b"Oui, AZ-900 est incluse."
