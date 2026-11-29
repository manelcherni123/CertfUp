"""Extraction des modules depuis le guide officiel fourni par l'admin."""

import pytest

from ai_engine import planner
from catalog import plan_extractor as px
from catalog.models import Chapitre, ModuleFormation
from journey.models import ParcoursCertification
from revision_plans.models import PlanningRevision, TacheRevision

pytestmark = pytest.mark.django_db

# Page type « Study guide » Microsoft Learn (structure : titres avec pourcentage + listes).
MS_HTML = """
<html><body><nav>Menu Navigation Learn</nav><main>
<h1>Study guide for Exam AZ-900: Microsoft Azure Fundamentals</h1>
<p>Last updated: November 12, 2025</p>
<h2>Skills measured</h2>
<h3>Describe cloud concepts (25–30%)</h3>
<ul><li>Define cloud computing</li><li>Describe the shared responsibility model</li>
<li>Describe the benefits of using cloud services</li></ul>
<h3>Describe Azure architecture and services (35–40%)</h3>
<ul><li>Describe the core architectural components of Azure</li>
<li>Describe Azure compute and networking services</li></ul>
<h3>Describe Azure management and governance (30–35%)</h3>
<ul><li>Describe cost management in Azure</li><li>Describe features and tools in Azure for governance</li></ul>
<p>Passing score 70%</p>
</main><footer>Footer</footer></body></html>
"""

# Page type AWS : « Domain N: … X% of scored content ».
AWS_HTML = """<main>
<h2>Content outline</h2>
<p>Domain 1: Cloud Concepts 24% of scored content</p>
<p>Task Statement 1.1: Define the benefits of the AWS Cloud.</p>
<p>Domain 2: Security and Compliance 30% of scored content</p>
<p>Domain 3: Cloud Technology and Services 34% of scored content</p>
<p>Domain 4: Billing, Pricing, and Support 12% of scored content</p>
""" + "<p>Texte de remplissage pour dépasser la taille minimale. </p>" * 60 + "</main>"

# Tableau : « 1.0 Network Fundamentals 20% ».
TABLE_HTML = """<table>
<tr><td>1.0 Network Fundamentals</td><td>20%</td></tr>
<tr><td>2.0 Network Access</td><td>20%</td></tr>
<tr><td>3.0 IP Connectivity</td><td>25%</td></tr>
<tr><td>4.0 IP Services</td><td>10%</td></tr>
<tr><td>5.0 Security Fundamentals</td><td>15%</td></tr>
<tr><td>6.0 Automation and Programmability</td><td>10%</td></tr>
</table><p>""" + "Texte. " * 40 + "</p>"


@pytest.fixture
def offline_llm(monkeypatch):
    """Pas de clé OpenAI : on exerce la lecture directe de la page."""
    def _no_key(text):
        raise px.PlanExtractionError("OPENAI_API_KEY absente", "llm_non_configure")
    monkeypatch.setattr(px, "call_llm_extract", _no_key)


def serve(monkeypatch, html):
    monkeypatch.setattr(px, "fetch_guide_text", lambda url: px.html_to_text(html))


# --------------------------------------------------------------------------- lecture directe


def test_microsoft_page_modules_and_weights(offline_llm):
    plan = px.extract_from_text(px.html_to_text(MS_HTML), source_url="https://learn.microsoft.com/x")
    assert plan.methode == "heuristique" and plan.confiance == "officielle"
    assert [m.titre for m in plan.modules] == [
        "Describe cloud concepts",
        "Describe Azure architecture and services",
        "Describe Azure management and governance",
    ]
    assert abs(sum(m.poids for m in plan.modules) - 100) < 0.1
    assert [c.titre for c in plan.modules[0].chapitres][:2] == [
        "Define cloud computing", "Describe the shared responsibility model"]
    assert "Passing" not in " ".join(m.titre for m in plan.modules)
    assert plan.version and "2025" in plan.version


def test_aws_domain_pages(offline_llm):
    plan = px.extract_from_text(px.html_to_text(AWS_HTML))
    assert [m.titre for m in plan.modules][:2] == ["Cloud Concepts", "Security and Compliance"]
    assert len(plan.modules) == 4
    assert plan.modules[0].chapitres[0].titre == "Define the benefits of the AWS Cloud"


def test_table_pages(offline_llm):
    plan = px.extract_from_text(px.html_to_text(TABLE_HTML))
    assert plan.modules[0].titre == "Network Fundamentals"
    assert len(plan.modules) == 6 and abs(sum(m.poids for m in plan.modules) - 100) < 0.1


def test_page_without_domains_is_rejected(offline_llm):
    with pytest.raises(px.PlanExtractionError):
        px.extract_from_text("Bienvenue sur notre site. " * 20)


# --------------------------------------------------------------------------- sécurité URL


@pytest.mark.parametrize("url", [
    "http://localhost:8000/admin", "http://127.0.0.1/", "http://169.254.169.254/latest/meta-data",
    "http://10.0.0.5/guide", "file:///etc/passwd", "ftp://example.com/x",
])
def test_non_public_urls_are_refused(url):
    with pytest.raises(px.PlanExtractionError):
        px.check_public_url(url)


# --------------------------------------------------------------------------- API admin


def test_admin_provides_guide_url_and_extracts(auth_api, admin, make_certification, monkeypatch, offline_llm):
    cert = make_certification(code="AZ-900X", nom="Azure Fundamentals")
    serve(monkeypatch, MS_HTML)
    api = auth_api(admin)
    patched = api.patch(f"/api/v1/certifications/{cert.id}/",
                        {"guide_officiel_url": "https://learn.microsoft.com/credentials/az-900"},
                        format="json")
    assert patched.status_code == 200, patched.data
    assert patched.data["guide_officiel_url"] == "https://learn.microsoft.com/credentials/az-900"

    res = api.post(f"/api/v1/certifications/{cert.id}/extraire-programme/", {}, format="json")
    assert res.status_code == 200, res.data
    assert res.data["confiance"] == "officielle" and res.data["nb_modules"] == 3
    titles = list(cert.modules.order_by("ordre").values_list("titre", flat=True))
    assert titles[0] == "Describe cloud concepts"
    assert all(m.niveau_confiance == "officielle" and m.source == "officiel" for m in cert.modules.all())
    assert Chapitre.objects.filter(module__certification=cert).count() == 7
    assert cert.modules.first().poids_pourcent is not None


def test_extraction_requires_a_link(auth_api, admin, make_certification):
    cert = make_certification(source_url=None, provider_url=None)
    res = auth_api(admin).post(f"/api/v1/certifications/{cert.id}/extraire-programme/")
    assert res.status_code == 400 and res.data["code"] == "lien_absent"


def test_failed_extraction_changes_nothing(auth_api, admin, make_certification):
    cert = make_certification(guide_officiel_url="https://learn.microsoft.com/x")
    res = auth_api(admin).post(f"/api/v1/certifications/{cert.id}/extraire-programme/")
    assert res.status_code == 422 and res.data["errors"]
    assert not cert.modules.exists()


def test_admin_programme_is_protected_unless_replaced(auth_api, admin, make_certification,
                                                      monkeypatch, offline_llm):
    cert = make_certification(guide_officiel_url="https://learn.microsoft.com/x")
    ModuleFormation.objects.create(certification=cert, titre="Mon module", ordre=1, source="admin")
    serve(monkeypatch, MS_HTML)
    api = auth_api(admin)
    url = f"/api/v1/certifications/{cert.id}/extraire-programme/"
    refused = api.post(url, {}, format="json")
    assert refused.status_code == 409 and refused.data["code"] == "programme_existant"
    assert cert.modules.get().titre == "Mon module"
    replaced = api.post(url, {"remplacer": True}, format="json")
    assert replaced.status_code == 200
    assert not cert.modules.filter(titre="Mon module").exists() and cert.modules.count() == 3


def test_student_cannot_extract(auth_api, student, make_certification):
    cert = make_certification(guide_officiel_url="https://learn.microsoft.com/x")
    assert auth_api(student).post(f"/api/v1/certifications/{cert.id}/extraire-programme/").status_code == 403


def test_invalid_guide_url_is_rejected(auth_api, admin, make_certification):
    cert = make_certification()
    res = auth_api(admin).patch(f"/api/v1/certifications/{cert.id}/",
                                {"guide_officiel_url": "javascript:alert(1)"}, format="json")
    assert res.status_code == 400


# --------------------------------------------------------------------------- planning


def _start(api, cert):
    return api.post("/api/v1/me/parcours/commencer/", {
        "certification_id": cert.id, "duree_seance_minutes": 60,
        "disponibilites": [{"jour_semaine": 0, "duree_disponible_minutes": 120},
                           {"jour_semaine": 3, "duree_disponible_minutes": 120}],
    }, format="json")


def test_generic_plan_is_replaced_by_official_modules_at_generation(
        auth_api, student, make_certification, monkeypatch, offline_llm):
    """Régression : « Étudier : Étudier le contenu de la certification (partie 1/18) »."""
    cert = make_certification(code="AZ-900Y", guide_officiel_url="https://learn.microsoft.com/x",
                              duree_preparation_heures=20)
    old = ModuleFormation.objects.create(
        certification=cert, titre="Étudier le contenu de la certification", ordre=1,
        source="extraction", niveau_confiance="estimee")
    Chapitre.objects.create(module=old, titre="Étudier le contenu de la certification", ordre=1)
    serve(monkeypatch, MS_HTML)

    res = _start(auth_api(student), cert)
    assert res.status_code == 201 and res.data["planning_id"], res.data
    titles = set(TacheRevision.objects.filter(seance__planning_id=res.data["planning_id"])
                 .values_list("titre", flat=True))
    joined = " | ".join(titles)
    assert "contenu de la certification" not in joined.lower()
    assert "Étudier : Étudier" not in joined
    assert any(t.startswith("Étudier : Define cloud computing") or
               t.startswith("Étudier : Describe cloud concepts") for t in titles), titles
    plan = PlanningRevision.objects.get(pk=res.data["planning_id"])
    assert plan.parametres["provenance"] == "officielle"


def test_study_title_strips_legacy_prefix():
    assert planner._study_title("Étudier le contenu de la certification") == \
        "Étudier : le contenu de la certification"
    assert planner._study_title("Étudier : Réseaux") == "Étudier : Réseaux"
    assert planner._study_title("Réseaux") == "Étudier : Réseaux"


def test_auto_extraction_is_rate_limited_and_never_touches_admin_modules(
        make_certification, monkeypatch, offline_llm):
    cert = make_certification(guide_officiel_url="https://learn.microsoft.com/x")
    ModuleFormation.objects.create(certification=cert, titre="Mon module", ordre=1, source="admin")
    serve(monkeypatch, MS_HTML)
    assert px.auto_ensure_plan(cert) is None
    assert cert.modules.get().titre == "Mon module"

    other = make_certification(guide_officiel_url="https://learn.microsoft.com/y")
    calls = []
    monkeypatch.setattr(px, "fetch_guide_text", lambda url: calls.append(url) or "x")
    px.auto_ensure_plan(other)
    px.auto_ensure_plan(other)
    assert len(calls) == 1  # une seule tentative réseau dans la fenêtre de 6 h
