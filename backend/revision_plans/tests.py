"""US10–US13 — disponibilités, génération, consultation, adaptation, tâches."""

from datetime import timedelta

import pytest
from django.utils import timezone

from ai_engine import planner
from catalog.models import Certification
from catalog.services import import_tekup_catalog
from favorites.models import Favori
from journey.models import ParcoursCertification
from revision_plans.models import PlanningRevision, TacheRevision

pytestmark = pytest.mark.django_db
START = "/api/v1/me/parcours/commencer/"


@pytest.fixture
def catalog(db):
    import_tekup_catalog()


def start_payload(code, **kw):
    cert = Certification.objects.get(code=code)
    payload = {
        "certification_id": cert.id,
        "disponibilites": [{"jour_semaine": 0, "duree_disponible_minutes": 60},
                           {"jour_semaine": 2, "duree_disponible_minutes": 90},
                           {"jour_semaine": 5, "duree_disponible_minutes": 120}],
        "duree_seance_minutes": 60,
        "volume_horaire_estime": 20,
    }
    payload.update(kw)
    return payload


def all_tasks(plan_id):
    return list(TacheRevision.objects.filter(seance__planning_id=plan_id).order_by("date_prevue",
                                                                                  "ordre"))


def test_start_certification_full_flow(api, student, catalog):
    api.force_authenticate(user=student)
    cert = Certification.objects.get(code="AZ-900")
    Favori.objects.create(student=student, certification=cert)
    response = api.post(START, start_payload("AZ-900"), format="json")
    assert response.status_code == 201, response.data
    assert response.data["planning_erreur"] is None
    parcours = ParcoursCertification.objects.get(student=student, certification=cert)
    assert parcours.statut == "en_cours"
    assert parcours.disponibilites.count() == 3
    assert Favori.objects.filter(student=student, certification=cert).exists()
    plan = PlanningRevision.objects.get(pk=response.data["planning_id"])
    assert plan.source_volume == "etudiant"
    assert any("estimation" in w for w in plan.avertissements)
    again = api.post(START, start_payload("AZ-900"), format="json")
    assert again.status_code == 409


def test_generated_plan_respects_availability(api, student, catalog):
    api.force_authenticate(user=student)
    response = api.post(START, start_payload("AZ-900"), format="json")
    plan = PlanningRevision.objects.get(pk=response.data["planning_id"])
    allowed = {0: 60, 2: 90, 5: 120}
    per_day = {}
    for seance in plan.seances.all():
        assert seance.date.weekday() in allowed
        assert seance.duree_estimee <= 60  # session length requested
        per_day[seance.date] = per_day.get(seance.date, 0) + seance.duree_estimee
    for day, minutes in per_day.items():
        assert minutes <= allowed[day.weekday()]
    tasks = all_tasks(plan.id)
    # Work load = 20 h; study + revision tasks + the published mock exam (none here).
    assert sum(t.duree_estimee for t in tasks) == plan.volume_total_minutes
    assert abs(plan.volume_total_minutes - 20 * 60) <= 30
    assert plan.date_debut >= timezone.localdate()
    assert plan.date_fin_estimee == max(t.date_prevue for t in tasks)
    # Official module weights are respected (35–40 % module is the largest one).
    by_module = {}
    for task in tasks:
        by_module[task.module_id] = by_module.get(task.module_id, 0) + task.duree_estimee
    modules = list(Certification.objects.get(code="AZ-900").modules.order_by("ordre"))
    assert by_module[modules[1].id] > by_module[modules[0].id]


def test_plan_without_official_programme_is_flagged_as_estimated(api, student, catalog):
    """Sans programme officiel, un plan est construit mais signalé comme « estimé »
    (jamais présenté comme officiel) ; sans aucune donnée exploitable, pas de faux plan."""
    api.force_authenticate(user=student)
    response = api.post(START, start_payload("CKA"), format="json")
    assert response.status_code == 201
    if response.data["planning_id"] is not None:
        plan = PlanningRevision.objects.get(pk=response.data["planning_id"])
        assert plan.parametres.get("provenance") != "officielle"
    else:
        assert response.data["planning_erreur"]["code"] in ("programme_absent", "volume_absent")


def test_availability_validation(api, student, catalog):
    api.force_authenticate(user=student)
    empty = api.post(START, start_payload("AZ-900", disponibilites=[]), format="json")
    assert empty.status_code == 400 and "disponibilites" in empty.data
    dup = api.post(START, start_payload("AZ-900", disponibilites=[
        {"jour_semaine": 1, "duree_disponible_minutes": 60},
        {"jour_semaine": 1, "duree_disponible_minutes": 30}]), format="json")
    assert dup.status_code == 400
    bad = api.post(START, start_payload("AZ-900", disponibilites=[
        {"jour_semaine": 9, "duree_disponible_minutes": 50}]), format="json")
    assert bad.status_code == 400


def test_task_tracking_and_progress(api, student, catalog):
    api.force_authenticate(user=student)
    response = api.post(START, start_payload("AZ-900"), format="json")
    plan_id = response.data["planning_id"]
    task = all_tasks(plan_id)[0]
    done = api.patch(f"/api/v1/me/taches/{task.id}/", {"statut": "terminee"}, format="json")
    assert done.status_code == 200
    assert done.data["tache"]["statut"] == "terminee"
    assert done.data["tache"]["date_realisation"]
    assert done.data["progression"]["minutes_terminees"] == task.duree_estimee
    undo = api.patch(f"/api/v1/me/taches/{task.id}/", {"statut": "a_faire"}, format="json")
    assert undo.data["tache"]["date_realisation"] is None
    assert api.patch(f"/api/v1/me/taches/{task.id}/", {"statut": "x"}, format="json").status_code == 400


def test_late_status_is_computed(api, student, catalog):
    api.force_authenticate(user=student)
    response = api.post(START, start_payload("AZ-900"), format="json")
    task = all_tasks(response.data["planning_id"])[0]
    TacheRevision.objects.filter(pk=task.pk).update(
        date_prevue=timezone.localdate() - timedelta(days=2))
    data = api.get(f"/api/v1/me/taches/{task.id}/").data
    assert data["statut"] == "a_faire" and data["statut_affiche"] == "en_retard"
    late = api.get("/api/v1/me/taches/", {"statut": "en_retard"}).data
    assert [t["id"] for t in late] == [task.id]


def test_adaptation_keeps_history(api, student, catalog):
    api.force_authenticate(user=student)
    response = api.post(START, start_payload("AZ-900"), format="json")
    parcours_id = response.data["parcours"]["id"]
    first_plan = PlanningRevision.objects.get(pk=response.data["planning_id"])
    tasks = all_tasks(first_plan.id)
    for task in tasks[:3]:
        api.patch(f"/api/v1/me/taches/{task.id}/", {"statut": "terminee"}, format="json")
    done_minutes = sum(t.duree_estimee for t in tasks[:3])

    # Changing availability then adapting requires confirmation.
    dispo = api.put(f"/api/v1/me/parcours/{parcours_id}/disponibilites/", {
        "disponibilites": [{"jour_semaine": 6, "duree_disponible_minutes": 240}]}, format="json")
    assert dispo.status_code == 200 and len(dispo.data["disponibilites"]) == 1
    refused = api.post(f"/api/v1/me/parcours/{parcours_id}/planning/adapter/", {}, format="json")
    assert refused.status_code == 409 and refused.data["code"] == "confirmation_requise"
    adapted = api.post(f"/api/v1/me/parcours/{parcours_id}/planning/adapter/",
                       {"confirmer": True}, format="json")
    assert adapted.status_code == 201
    new_plan = adapted.data["planning"]
    # Le changement de disponibilités a déjà déclenché une replanification automatique (v2) ;
    # l'adaptation explicite crée donc une version supplémentaire.
    assert new_plan["version"] >= 2 and new_plan["motif"] == "adaptation"
    first_plan.refresh_from_db()
    assert first_plan.statut == "archive"
    assert TacheRevision.objects.filter(seance__planning=first_plan, statut="terminee").count() == 3
    assert len(adapted.data["historique_terminees"]) == 3
    new_tasks = all_tasks(new_plan["id"])
    assert all(t.date_prevue.weekday() == 6 for t in new_tasks)
    assert sum(t.duree_estimee for t in new_tasks) == first_plan.volume_total_minutes - done_minutes
    assert adapted.data["progression"]["minutes_terminees"] == done_minutes
    # Archived tasks cannot be modified anymore.
    old = api.patch(f"/api/v1/me/taches/{tasks[5].id}/", {"statut": "terminee"}, format="json")
    assert old.status_code == 400


def test_plan_and_tasks_are_private(api, student, catalog):
    api.force_authenticate(user=student)
    response = api.post(START, start_payload("AZ-900"), format="json")
    task = all_tasks(response.data["planning_id"])[0]
    other = student.__class__.objects.create_user(email="x@certiup.tn", password="MotDePasse123!",
                                                  first_name="X", last_name="Y")
    api.force_authenticate(user=other)
    parcours_id = response.data["parcours"]["id"]
    assert api.get(f"/api/v1/me/parcours/{parcours_id}/planning/").status_code == 404
    assert api.patch(f"/api/v1/me/taches/{task.id}/", {"statut": "terminee"},
                     format="json").status_code == 404
    assert api.get("/api/v1/me/taches/").data == []


def test_planning_includes_mock_exam_with_real_duration(api, student, catalog, admin):
    cert = Certification.objects.get(code="PCEP")
    api.force_authenticate(user=admin)
    api.post("/api/v1/admin/examens-blancs/", {
        "certification_id": cert.id, "titre": "Examen blanc PCEP", "duree_minutes": 40,
        "note_reussite": 70, "questions": [{"texte": "Q", "theme": "T", "options": [
            {"texte": "A", "est_correcte": True}, {"texte": "B", "est_correcte": False}]}]},
        format="json")
    api.force_authenticate(user=student)
    response = api.post(START, start_payload("PCEP"), format="json")
    tasks = all_tasks(response.data["planning_id"])
    exam_tasks = [t for t in tasks if t.type_tache == "examen_blanc"]
    assert len(exam_tasks) == 1 and exam_tasks[0].duree_estimee == 40
    assert tasks[-1].type_tache == "examen_blanc"


def test_planner_engine_unit():
    modules = [
        planner.ModuleInput(1, "M1", "24 %", None, [planner.ChapterInput(1, "C1", None, 2, ["a", "b"]),
                                                    planner.ChapterInput(2, "C2", None, 1, ["c"])]),
        planner.ModuleInput(2, "M2", "76 %", None, [planner.ChapterInput(3, "C3", None, 1, ["d"])]),
    ]
    units, source = planner.build_units(modules, volume_minutes=600)
    assert source == "volume"
    assert abs(sum(u.minutes for u in units) - 600) <= 15
    monday = timezone.localdate() - timedelta(days=timezone.localdate().weekday()) + timedelta(days=7)
    sessions, end = planner.schedule(units, {0: 120, 3: 45}, monday, session_minutes=60)
    assert sum(s.minutes for s in sessions) == sum(u.minutes for u in units)
    assert all(s.date.weekday() in (0, 3) for s in sessions)
    assert planner.parse_weight("25–30 %") == 27.5 and planner.parse_weight("9,5 %") == 9.5
    with pytest.raises(planner.PlanningDataError):
        planner.build_units([], 600)
