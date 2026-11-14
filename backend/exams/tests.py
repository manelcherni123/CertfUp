import pytest

from exams.models import ExamAttempt, MockExam, Option, Question

pytestmark = pytest.mark.django_db

URL = "/api/v1/admin/examens-blancs/"

# US14 — student-facing routes.
STUDENT_LIST = "/api/v1/me/examens-blancs/"
ATTEMPT_LIST = "/api/v1/me/tentatives/"


def student_detail(exam_id):
    return f"/api/v1/me/examens-blancs/{exam_id}/"


def start_url(exam_id):
    return f"/api/v1/me/examens-blancs/{exam_id}/tentatives/"


def submit_url(attempt_id):
    return f"/api/v1/me/tentatives/{attempt_id}/soumettre/"


def attempt_detail_url(attempt_id):
    return f"/api/v1/me/tentatives/{attempt_id}/"


def exam_payload(certification, **overrides):
    payload = {
        "certification_id": certification.id,
        "titre": "Examen blanc Azure Fundamentals",
        "duree_minutes": 45,
        "note_reussite": 70,
        "questions": [
            {
                "texte": "Qu'est-ce que le cloud computing ?",
                "theme": "Concepts cloud",
                "explication": "Le cloud permet d'utiliser des ressources à la demande.",
                "options": [
                    {"texte": "Des serveurs à la demande", "est_correcte": True},
                    {"texte": "Un type de contrat", "est_correcte": False},
                    {"texte": "Un langage de programmation", "est_correcte": False},
                    {"texte": "Une base de données", "est_correcte": False},
                ],
            },
            {
                "texte": "Quel service Azure héberge des machines virtuelles ?",
                "theme": "Services Azure",
                "explication": "Azure Virtual Machines.",
                "options": [
                    {"texte": "Azure VM", "est_correcte": True},
                    {"texte": "Azure Blob", "est_correcte": False},
                ],
            },
        ],
    }
    payload.update(overrides)
    return payload


def test_admin_list_exams(api, admin, make_certification):
    first = make_certification()
    second = make_certification()
    api.force_authenticate(user=admin)
    api.post(URL, exam_payload(first), format="json")
    api.post(URL, exam_payload(second, titre="Autre examen"), format="json")
    response = api.get(URL)
    assert response.status_code == 200
    results = response.data.get("results", response.data)
    assert len(results) == 2
    assert all(item["nb_questions"] == 2 for item in results)


def test_admin_create_exam_ok(api, admin, certification):
    api.force_authenticate(user=admin)
    response = api.post(URL, exam_payload(certification), format="json")
    assert response.status_code == 201
    assert response.data["nb_questions"] == 2
    assert MockExam.objects.count() == 1
    assert Question.objects.count() == 2
    assert Option.objects.count() == 6


def test_admin_create_exam_without_question(api, admin, certification):
    api.force_authenticate(user=admin)
    response = api.post(
        URL, exam_payload(certification, questions=[]), format="json"
    )
    assert response.status_code == 400
    assert "questions" in response.data


def test_question_too_few_options(api, admin, certification):
    api.force_authenticate(user=admin)
    payload = exam_payload(certification)
    payload["questions"][0]["options"] = [
        {"texte": "Seule option", "est_correcte": True}
    ]
    response = api.post(URL, payload, format="json")
    assert response.status_code == 400


def test_question_too_many_options(api, admin, certification):
    api.force_authenticate(user=admin)
    payload = exam_payload(certification)
    payload["questions"][0]["options"] = [
        {"texte": f"Option {i}", "est_correcte": i == 0} for i in range(7)
    ]
    response = api.post(URL, payload, format="json")
    assert response.status_code == 400


def test_question_without_correct_option(api, admin, certification):
    api.force_authenticate(user=admin)
    payload = exam_payload(certification)
    for option in payload["questions"][0]["options"]:
        option["est_correcte"] = False
    response = api.post(URL, payload, format="json")
    assert response.status_code == 400


def test_question_missing_texte_or_theme(api, admin, certification):
    api.force_authenticate(user=admin)
    payload = exam_payload(certification)
    del payload["questions"][0]["theme"]
    response = api.post(URL, payload, format="json")
    assert response.status_code == 400


def test_duree_out_of_range(api, admin, certification):
    api.force_authenticate(user=admin)
    response = api.post(
        URL, exam_payload(certification, duree_minutes=500), format="json"
    )
    assert response.status_code == 400
    assert "duree_minutes" in response.data


def test_note_reussite_out_of_range(api, admin, certification):
    api.force_authenticate(user=admin)
    response = api.post(
        URL, exam_payload(certification, note_reussite=150), format="json"
    )
    assert response.status_code == 400
    assert "note_reussite" in response.data


def test_one_exam_per_certification(api, admin, certification):
    api.force_authenticate(user=admin)
    first = api.post(URL, exam_payload(certification), format="json")
    assert first.status_code == 201
    second = api.post(URL, exam_payload(certification, titre="Doublon"), format="json")
    assert second.status_code == 400
    assert "certification_id" in second.data


def test_put_replaces_questions(api, admin, certification):
    api.force_authenticate(user=admin)
    created = api.post(URL, exam_payload(certification), format="json")
    exam_id = created.data["id"]

    new_payload = exam_payload(certification)
    new_payload["titre"] = "Examen modifié"
    new_payload["questions"] = [
        {
            "texte": "Nouvelle unique question ?",
            "theme": "Nouveau thème",
            "explication": "",
            "options": [
                {"texte": "Oui", "est_correcte": True},
                {"texte": "Non", "est_correcte": False},
            ],
        }
    ]
    response = api.put(f"{URL}{exam_id}/", new_payload, format="json")
    assert response.status_code == 200
    assert response.data["titre"] == "Examen modifié"
    assert response.data["nb_questions"] == 1
    assert Question.objects.filter(exam_id=exam_id).count() == 1


def test_patch_not_allowed(api, admin, certification):
    api.force_authenticate(user=admin)
    created = api.post(URL, exam_payload(certification), format="json")
    response = api.patch(
        f"{URL}{created.data['id']}/", {"titre": "X"}, format="json"
    )
    assert response.status_code == 405


def test_delete_exam(api, admin, certification):
    api.force_authenticate(user=admin)
    created = api.post(URL, exam_payload(certification), format="json")
    response = api.delete(f"{URL}{created.data['id']}/")
    assert response.status_code == 204
    assert MockExam.objects.count() == 0


def test_student_forbidden(api, student, certification):
    api.force_authenticate(user=student)
    assert api.get(URL).status_code == 403
    assert api.post(URL, exam_payload(certification), format="json").status_code == 403


# ---------------------------------------------------------------------------
# US14 — Mock exam taking and correction
# ---------------------------------------------------------------------------


def _answers_for(exam, correct=True):
    """Build a submission answering every question (correct or not)."""
    answers = []
    for question in exam.questions.prefetch_related("options"):
        options = list(question.options.all())
        target = options[0] if correct else options[-1]
        answers.append({"question_id": question.id, "option_id": target.id})
    return {"answers": answers}


def test_student_lists_available_exams(api, student, make_mock_exam, make_certification):
    active = make_certification()
    inactive = make_certification(est_active=False)
    make_mock_exam(active)
    make_mock_exam(inactive)
    api.force_authenticate(user=student)
    response = api.get(STUDENT_LIST)
    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]["nb_questions"] == 2
    assert response.data[0]["certification"]["id"] == active.id


def test_exam_detail_never_exposes_correct_answers(api, student, make_mock_exam, certification):
    exam = make_mock_exam(certification)
    api.force_authenticate(user=student)
    response = api.get(student_detail(exam.id))
    assert response.status_code == 200
    assert len(response.data["questions"]) == 2
    for question in response.data["questions"]:
        assert "explication" not in question
        for option in question["options"]:
            assert "est_correcte" not in option


def test_inactive_exam_detail_returns_404(api, student, make_mock_exam, make_certification):
    inactive = make_certification(est_active=False)
    exam = make_mock_exam(inactive)
    api.force_authenticate(user=student)
    assert api.get(student_detail(exam.id)).status_code == 404


def test_start_attempt_returns_questions_without_answers(api, student, make_mock_exam, certification):
    exam = make_mock_exam(certification)
    api.force_authenticate(user=student)
    response = api.post(start_url(exam.id), format="json")
    assert response.status_code == 201
    assert response.data["statut"] == "en_cours"
    assert len(response.data["exam"]["questions"]) == 2
    assert ExamAttempt.objects.filter(student=student, exam=exam).count() == 1


def test_start_attempt_reuses_open_attempt(api, student, make_mock_exam, certification):
    exam = make_mock_exam(certification)
    api.force_authenticate(user=student)
    first = api.post(start_url(exam.id), format="json")
    second = api.post(start_url(exam.id), format="json")
    assert first.data["id"] == second.data["id"]
    assert ExamAttempt.objects.count() == 1


def test_start_attempt_on_empty_exam_returns_400(api, student, make_mock_exam, certification):
    exam = make_mock_exam(certification, nb_questions=0)
    api.force_authenticate(user=student)
    response = api.post(start_url(exam.id), format="json")
    assert response.status_code == 400


def test_submit_all_correct_scores_100(api, student, make_mock_exam, certification):
    exam = make_mock_exam(certification, note_reussite=70)
    api.force_authenticate(user=student)
    attempt_id = api.post(start_url(exam.id), format="json").data["id"]
    response = api.post(submit_url(attempt_id), _answers_for(exam, correct=True), format="json")
    assert response.status_code == 200
    assert response.data["score"] == 100
    assert response.data["nb_correctes"] == 2
    assert response.data["reussi"] is True
    assert response.data["statut"] == "termine"
    attempt = ExamAttempt.objects.get(pk=attempt_id)
    assert attempt.score == 100
    assert attempt.submitted_at is not None


def test_submit_all_wrong_scores_0(api, student, make_mock_exam, certification):
    exam = make_mock_exam(certification)
    api.force_authenticate(user=student)
    attempt_id = api.post(start_url(exam.id), format="json").data["id"]
    response = api.post(submit_url(attempt_id), _answers_for(exam, correct=False), format="json")
    assert response.status_code == 200
    assert response.data["score"] == 0
    assert response.data["reussi"] is False


def test_submit_partial_scores_correctly(api, student, make_mock_exam, certification):
    exam = make_mock_exam(certification, nb_questions=4)
    api.force_authenticate(user=student)
    attempt_id = api.post(start_url(exam.id), format="json").data["id"]
    questions = list(exam.questions.prefetch_related("options"))
    answers = {
        "answers": [
            {"question_id": questions[0].id, "option_id": questions[0].options.all()[0].id},
            {"question_id": questions[1].id, "option_id": questions[1].options.all()[0].id},
            # Questions 3 and 4 left unanswered -> counted as incorrect.
        ]
    }
    response = api.post(submit_url(attempt_id), answers, format="json")
    assert response.status_code == 200
    assert response.data["nb_correctes"] == 2
    assert response.data["nb_questions"] == 4
    assert response.data["score"] == 50


def test_correction_lists_every_question(api, student, make_mock_exam, certification):
    exam = make_mock_exam(certification)
    api.force_authenticate(user=student)
    attempt_id = api.post(start_url(exam.id), format="json").data["id"]
    api.post(submit_url(attempt_id), _answers_for(exam, correct=True), format="json")
    response = api.get(attempt_detail_url(attempt_id))
    assert response.status_code == 200
    assert len(response.data["correction"]) == 2
    first = response.data["correction"][0]
    assert first["est_correcte"] is True
    assert first["selected_option"] is not None
    assert first["correct_option"] is not None
    assert first["explication"]


def test_correction_before_submission_returns_409(api, student, make_mock_exam, certification):
    exam = make_mock_exam(certification)
    api.force_authenticate(user=student)
    attempt_id = api.post(start_url(exam.id), format="json").data["id"]
    response = api.get(attempt_detail_url(attempt_id))
    assert response.status_code == 409


def test_cannot_resubmit_attempt(api, student, make_mock_exam, certification):
    exam = make_mock_exam(certification)
    api.force_authenticate(user=student)
    attempt_id = api.post(start_url(exam.id), format="json").data["id"]
    api.post(submit_url(attempt_id), _answers_for(exam), format="json")
    response = api.post(submit_url(attempt_id), _answers_for(exam), format="json")
    assert response.status_code == 409


def test_reject_foreign_question(api, student, make_mock_exam, make_certification):
    exam = make_mock_exam(make_certification())
    other_exam = make_mock_exam(make_certification())
    foreign_question = other_exam.questions.first()
    api.force_authenticate(user=student)
    attempt_id = api.post(start_url(exam.id), format="json").data["id"]
    payload = {
        "answers": [
            {"question_id": foreign_question.id, "option_id": foreign_question.options.first().id}
        ]
    }
    response = api.post(submit_url(attempt_id), payload, format="json")
    assert response.status_code == 400


def test_reject_foreign_option(api, student, make_mock_exam, certification):
    exam = make_mock_exam(certification)
    question = exam.questions.first()
    other_question = exam.questions.last()
    foreign_option = other_question.options.first()
    api.force_authenticate(user=student)
    attempt_id = api.post(start_url(exam.id), format="json").data["id"]
    payload = {"answers": [{"question_id": question.id, "option_id": foreign_option.id}]}
    response = api.post(submit_url(attempt_id), payload, format="json")
    assert response.status_code == 400


def test_reject_duplicate_question_answers(api, student, make_mock_exam, certification):
    exam = make_mock_exam(certification)
    question = exam.questions.first()
    option = question.options.first()
    api.force_authenticate(user=student)
    attempt_id = api.post(start_url(exam.id), format="json").data["id"]
    payload = {
        "answers": [
            {"question_id": question.id, "option_id": option.id},
            {"question_id": question.id, "option_id": option.id},
        ]
    }
    response = api.post(submit_url(attempt_id), payload, format="json")
    assert response.status_code == 400


def test_cannot_access_other_student_attempt(api, student, other_student, make_mock_exam, certification):
    exam = make_mock_exam(certification)
    attempt = ExamAttempt.objects.create(student=other_student, exam=exam, nb_questions=2)
    api.force_authenticate(user=student)
    assert api.get(attempt_detail_url(attempt.id)).status_code == 404
    assert api.post(submit_url(attempt.id), {"answers": []}, format="json").status_code == 404


def test_attempt_list_only_own(api, student, other_student, make_mock_exam, certification):
    exam = make_mock_exam(certification)
    ExamAttempt.objects.create(
        student=other_student, exam=exam, statut="termine", score=100, nb_questions=2
    )
    mine = ExamAttempt.objects.create(
        student=student, exam=exam, statut="termine", score=50, nb_questions=2
    )
    api.force_authenticate(user=student)
    response = api.get(ATTEMPT_LIST)
    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]["id"] == mine.id


def test_student_endpoints_require_auth(api, make_mock_exam, certification):
    exam = make_mock_exam(certification)
    assert api.get(STUDENT_LIST).status_code == 401
    assert api.post(start_url(exam.id), format="json").status_code == 401


def test_admin_forbidden_on_student_routes(api, admin, make_mock_exam, certification):
    exam = make_mock_exam(certification)
    api.force_authenticate(user=admin)
    assert api.get(STUDENT_LIST).status_code == 403
    assert api.post(start_url(exam.id), format="json").status_code == 403


# ---------------------------------------------------------------------------
# Minimum question count (>= 20) and full retrieval
# ---------------------------------------------------------------------------

MIN_QUESTIONS = 20
SEED_CODES = ["AZ-900", "AWS-CP", "PCEP"]


def test_question_banks_are_well_formed():
    """Every bank must offer >= 20 unique, well-formed questions."""
    from exams.management.commands.seed_exam_questions import (
        QUESTION_BANKS,
        validate_bank,
    )

    assert QUESTION_BANKS, "La banque de questions ne doit pas être vide."
    for code, bank in QUESTION_BANKS.items():
        assert len(bank) >= MIN_QUESTIONS, (
            f"{code} doit contenir au moins {MIN_QUESTIONS} questions."
        )
        assert validate_bank(bank) == [], (
            f"{code} contient des questions invalides : {validate_bank(bank)}"
        )


def test_seed_exam_questions_reaches_minimum_and_is_idempotent(make_certification, make_mock_exam):
    from django.core.management import call_command

    for code in SEED_CODES:
        make_mock_exam(make_certification(code=code, nom=f"Cert {code}"), nb_questions=0)

    call_command("seed_exam_questions")

    for code in SEED_CODES:
        exam = MockExam.objects.get(certification__code=code)
        assert exam.questions.count() >= MIN_QUESTIONS
        assert exam.questions.count() == len(
            {q.texte.strip().lower() for q in exam.questions.all()}
        ), f"{code} contient des questions en double."
        for question in exam.questions.all():
            assert question.options.count() == 4
            assert sum(1 for o in question.options.all() if o.est_correcte) == 1

    counts = {
        code: MockExam.objects.get(certification__code=code).questions.count()
        for code in SEED_CODES
    }

    # Running the command again must not create duplicates.
    call_command("seed_exam_questions")
    assert {
        code: MockExam.objects.get(certification__code=code).questions.count()
        for code in SEED_CODES
    } == counts


def test_seed_exam_questions_preserves_existing_questions(make_certification, make_mock_exam):
    from django.core.management import call_command

    exam = make_mock_exam(make_certification(code="AZ-900"), nb_questions=1)
    existing = exam.questions.first()

    call_command("seed_exam_questions")

    exam.refresh_from_db()
    assert exam.questions.filter(pk=existing.pk).exists()
    assert exam.questions.count() == 26  # 1 existing + 25 from the bank


def test_student_retrieves_all_questions_without_answers(api, student, make_mock_exam, certification):
    exam = make_mock_exam(certification, nb_questions=25)
    api.force_authenticate(user=student)
    response = api.get(student_detail(exam.id))
    assert response.status_code == 200
    assert response.data["nb_questions"] == 25
    assert len(response.data["questions"]) == 25
    for question in response.data["questions"]:
        assert "explication" not in question
        for option in question["options"]:
            assert "est_correcte" not in option


def test_submit_scores_with_twenty_five_questions(api, student, make_mock_exam, certification):
    exam = make_mock_exam(certification, nb_questions=25, note_reussite=70)
    api.force_authenticate(user=student)
    attempt_id = api.post(start_url(exam.id), format="json").data["id"]
    response = api.post(submit_url(attempt_id), _answers_for(exam, correct=True), format="json")
    assert response.status_code == 200
    assert response.data["nb_questions"] == 25
    assert response.data["nb_correctes"] == 25
    assert response.data["score"] == 100
    assert response.data["reussi"] is True


def test_correction_returns_all_questions_for_large_exam(api, student, make_mock_exam, certification):
    exam = make_mock_exam(certification, nb_questions=25)
    api.force_authenticate(user=student)
    attempt_id = api.post(start_url(exam.id), format="json").data["id"]
    api.post(submit_url(attempt_id), _answers_for(exam, correct=True), format="json")
    response = api.get(attempt_detail_url(attempt_id))
    assert response.status_code == 200
    assert len(response.data["correction"]) == 25
    assert all(item["correct_option"] is not None for item in response.data["correction"])
