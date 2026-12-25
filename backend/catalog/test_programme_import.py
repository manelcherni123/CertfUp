"""US04/US05 — import TEK-UP, fiches détaillées, programme (modules/chapitres/ressources)."""

import pytest

from catalog.models import Certification, Chapitre, ModuleFormation, RessourcePedagogique
from catalog.services import import_tekup_catalog, load_catalog_file

pytestmark = pytest.mark.django_db


def test_import_is_idempotent_and_sourced():
    data = load_catalog_file()
    first = import_tekup_catalog(data)
    counts = (Certification.objects.count(), ModuleFormation.objects.count(),
              Chapitre.objects.count(), RessourcePedagogique.objects.count())
    second = import_tekup_catalog(data)
    assert first["crees"] == len(data["certifications"]) == 115
    assert second["crees"] == 0 and second["modules"] == 0 and second["chapitres"] == 0
    assert counts == (Certification.objects.count(), ModuleFormation.objects.count(),
                      Chapitre.objects.count(), RessourcePedagogique.objects.count())
    # Every certification keeps its official source and consultation date.
    assert not Certification.objects.filter(source_url__isnull=True).exists()
    assert not Certification.objects.filter(date_consultation_source__isnull=True).exists()
    assert Certification.objects.filter(source_catalogue="https://tek-up.de/certif/").count() == 98


def test_import_never_invents_unknown_values():
    import_tekup_catalog()
    cert = Certification.objects.get(code="CKA")
    assert cert.statut_verification == "partiel"
    for field in ("description", "duree_preparation_heures", "valeur_indicative", "niveau",
                  "incluse_frais_tekup", "duree_examen_minutes"):
        assert getattr(cert, field) is None, field
    detailed = Certification.objects.get(code="AWS-CCP")
    assert detailed.statut_verification == "verifie"
    assert detailed.duree_examen_minutes == 90 and detailed.nombre_questions == 65
    assert str(detailed.valeur_indicative) == "100.00" and detailed.devise == "USD"
    assert detailed.prix_etudiant is None  # never presented as a price to pay
    assert detailed.provenance["valeur_indicative"] == "officiel"
    assert detailed.modules.count() == 4
    assert Certification.objects.get(code="AI-900").statut_editeur == "retiree"


def test_import_keeps_admin_edits(api, admin):
    import_tekup_catalog()
    cert = Certification.objects.get(code="CKA")
    api.force_authenticate(user=admin)
    response = api.patch(f"/api/v1/certifications/{cert.id}/",
                         {"description": "Description rédigée par l'administration."},
                         format="json")
    assert response.status_code == 200
    assert response.data["provenance"]["description"] == "admin"
    assert response.data["statut_verification"] == "admin"
    import_tekup_catalog()
    cert.refresh_from_db()
    assert cert.description == "Description rédigée par l'administration."


def test_import_hides_legacy_rows_without_deleting(make_certification):
    legacy = make_certification(code="POSTMAN-API", nom="Postman API")
    report = import_tekup_catalog()
    legacy.refresh_from_db()
    assert report["hors_catalogue"] == 1
    assert legacy.est_active is False and legacy.statut_verification == "hors_catalogue"


def test_detail_exposes_programme_and_sources(api, student):
    import_tekup_catalog()
    cert = Certification.objects.get(code="AZ-900")
    api.force_authenticate(user=student)
    response = api.get(f"/api/v1/certifications/{cert.id}/")
    assert response.status_code == 200
    data = response.data
    assert [m["poids_examen"] for m in data["programme"]] == ["25–30 %", "35–40 %", "30–35 %"]
    assert data["programme"][0]["chapitres"][0]["contenu_points"]
    assert data["source_url"].startswith("https://learn.microsoft.com")
    assert any(r["type_ressource"] == "lien" for r in data["ressources"])


def test_search_and_filters(api, student):
    import_tekup_catalog()
    api.force_authenticate(user=student)
    assert api.get("/api/v1/certifications/", {"search": "200-301"}).data["count"] == 1
    data = api.get("/api/v1/certifications/", {"domaine": "telecom", "page_size": 50}).data
    assert data["count"] == 9
    data = api.get("/api/v1/certifications/", {"fournisseur": "huawei", "page_size": 50}).data
    assert data["count"] == 13
    data = api.get("/api/v1/certifications/", {"a_programme": "true", "page_size": 50}).data
    assert data["count"] == 8
    options = api.get("/api/v1/certifications/options/").data
    assert "Sécurité offensive (Red Team)" in options["sous_domaines"]["securite"]


def _module_payload(cert, **kw):
    return {"certification": cert.id, "titre": "Module A", "description": "Desc",
            "objectifs": ["Objectif 1"], "duree_estimee_minutes": 120, **kw}


def test_admin_manages_modules_chapters_resources(api, admin, certification):
    api.force_authenticate(user=admin)
    m1 = api.post("/api/v1/admin/modules/", _module_payload(certification), format="json")
    m2 = api.post("/api/v1/admin/modules/", _module_payload(certification, titre="Module B"),
                  format="json")
    assert m1.status_code == 201 and m2.data["ordre"] == 2 and m2.data["source"] == "admin"
    chapter = api.post("/api/v1/admin/chapitres/", {
        "module": m1.data["id"], "titre": "Chapitre 1", "contenu": "Point 1\nPoint 2",
        "duree_estimee_minutes": 45, "competences": ["Compétence X"]}, format="json")
    assert chapter.status_code == 201 and chapter.data["contenu_points"] == ["Point 1", "Point 2"]
    res = api.post("/api/v1/admin/ressources/", {
        "certification": certification.id, "module": m1.data["id"], "chapitre": chapter.data["id"],
        "titre": "Doc", "type_ressource": "document", "url": "https://example.org/doc"},
        format="json")
    assert res.status_code == 201
    upd = api.patch(f"/api/v1/admin/chapitres/{chapter.data['id']}/", {"titre": "Chapitre 1 bis"},
                    format="json")
    assert upd.data["titre"] == "Chapitre 1 bis"
    reorder = api.post("/api/v1/admin/modules/reordonner/", {
        "certification": certification.id, "ordre": [m2.data["id"], m1.data["id"]]}, format="json")
    assert reorder.status_code == 200 and [m["titre"] for m in reorder.data] == ["Module B", "Module A"]
    bad = api.post("/api/v1/admin/modules/reordonner/", {
        "certification": certification.id, "ordre": [m2.data["id"]]}, format="json")
    assert bad.status_code == 400
    programme = api.get(f"/api/v1/certifications/{certification.id}/programme/").data
    assert programme[1]["chapitres"][0]["ressources"][0]["titre"] == "Doc"
    assert api.delete(f"/api/v1/admin/modules/{m1.data['id']}/").status_code == 204
    assert not Chapitre.objects.filter(pk=chapter.data["id"]).exists()


def test_resource_must_belong_to_certification(api, admin, make_certification):
    a, b = make_certification(), make_certification()
    api.force_authenticate(user=admin)
    module = api.post("/api/v1/admin/modules/", _module_payload(a), format="json").data
    res = api.post("/api/v1/admin/ressources/", {"certification": b.id, "module": module["id"],
                                                  "titre": "X", "type_ressource": "lien"},
                   format="json")
    assert res.status_code == 400 and "module" in res.data


def test_student_cannot_manage_programme(api, student, certification):
    api.force_authenticate(user=student)
    assert api.get("/api/v1/admin/modules/").status_code == 403
    assert api.post("/api/v1/admin/modules/", _module_payload(certification),
                    format="json").status_code == 403
    assert api.post("/api/v1/admin/chapitres/", {}, format="json").status_code == 403


def test_admin_amount_requires_currency(api, admin, certification):
    api.force_authenticate(user=admin)
    response = api.patch(f"/api/v1/certifications/{certification.id}/",
                         {"valeur_indicative": "120.00"}, format="json")
    assert response.status_code == 400 and "devise" in response.data
