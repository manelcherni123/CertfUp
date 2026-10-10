import pytest

from accounts.models import User

pytestmark = pytest.mark.django_db

REGISTER_URL = "/api/v1/auth/register/"
LOGIN_URL = "/api/v1/auth/login/"
REFRESH_URL = "/api/v1/auth/refresh/"
LOGOUT_URL = "/api/v1/auth/logout/"
ME_URL = "/api/v1/auth/me/"
CHANGE_PASSWORD_URL = "/api/v1/auth/change-password/"


def register_payload(**overrides):
    payload = {
        "email": "nouveau@certiup.tn",
        "password": "MotDePasse123!",
        "password_confirm": "MotDePasse123!",
        "first_name": "Nour",
        "last_name": "Trabelsi",
        "niveau_etude": "ing1",
        "filiere": "genie_logiciel",
        "centres_interet": ["cloud", "ia_data"],
        "objectifs_carriere": "Devenir architecte cloud.",
    }
    payload.update(overrides)
    return payload


def test_register_ok(api):
    response = api.post(REGISTER_URL, register_payload(), format="json")
    assert response.status_code == 201
    assert "access" in response.data
    assert "refresh" in response.data
    assert response.data["user"]["role"] == "student"
    assert response.data["user"]["centres_interet"] == ["cloud", "ia_data"]
    assert User.objects.filter(email="nouveau@certiup.tn").exists()


def test_register_duplicate_email(api, student):
    response = api.post(
        REGISTER_URL, register_payload(email=student.email), format="json"
    )
    assert response.status_code == 400
    assert "email" in response.data


def test_register_weak_password(api):
    response = api.post(
        REGISTER_URL,
        register_payload(password="123", password_confirm="123"),
        format="json",
    )
    assert response.status_code == 400
    assert "password" in response.data


def test_register_cannot_become_admin(api):
    response = api.post(
        REGISTER_URL, register_payload(role="admin"), format="json"
    )
    assert response.status_code == 201
    user = User.objects.get(email="nouveau@certiup.tn")
    assert user.role == "student"


def test_register_passwords_mismatch(api):
    response = api.post(
        REGISTER_URL,
        register_payload(password_confirm="AutreMotDePasse123!"),
        format="json",
    )
    assert response.status_code == 400
    assert "password_confirm" in response.data


def test_login_ok(api, student):
    response = api.post(
        LOGIN_URL,
        {"email": student.email, "password": "MotDePasse123!"},
        format="json",
    )
    assert response.status_code == 200
    assert "access" in response.data
    assert response.data["user"]["email"] == student.email


def test_login_wrong_password(api, student):
    response = api.post(
        LOGIN_URL, {"email": student.email, "password": "mauvais"}, format="json"
    )
    assert response.status_code == 401
    assert "detail" in response.data


def test_refresh(api, student):
    login = api.post(
        LOGIN_URL,
        {"email": student.email, "password": "MotDePasse123!"},
        format="json",
    )
    response = api.post(
        REFRESH_URL, {"refresh": login.data["refresh"]}, format="json"
    )
    assert response.status_code == 200
    assert "access" in response.data


def test_logout_blacklists_refresh(api, student):
    login = api.post(
        LOGIN_URL,
        {"email": student.email, "password": "MotDePasse123!"},
        format="json",
    )
    access, refresh = login.data["access"], login.data["refresh"]
    api.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    response = api.post(LOGOUT_URL, {"refresh": refresh}, format="json")
    assert response.status_code == 204

    retry = api.post(REFRESH_URL, {"refresh": refresh}, format="json")
    assert retry.status_code == 401


def test_me_get(api, student):
    api.force_authenticate(user=student)
    response = api.get(ME_URL)
    assert response.status_code == 200
    assert response.data["email"] == student.email
    assert response.data["role"] == "student"
    assert response.data["centres_interet"] == ["cloud", "ia_data"]


def test_me_patch_student(api, student):
    api.force_authenticate(user=student)
    response = api.patch(
        ME_URL,
        {"first_name": "Nouveau", "centres_interet": ["securite"]},
        format="json",
    )
    assert response.status_code == 200
    student.refresh_from_db()
    assert student.first_name == "Nouveau"
    assert student.centres_interet == "securite"


def test_me_patch_admin_cannot_set_student_fields(api, admin):
    api.force_authenticate(user=admin)
    response = api.patch(ME_URL, {"niveau_etude": "ing2"}, format="json")
    assert response.status_code == 400


def test_me_patch_email_updates_and_lowercases(api, student):
    api.force_authenticate(user=student)
    response = api.patch(ME_URL, {"email": "NOUVEAU@CERTIUP.TN"}, format="json")
    assert response.status_code == 200
    student.refresh_from_db()
    assert student.email == "nouveau@certiup.tn"


def test_me_patch_email_already_taken(api, student, admin):
    api.force_authenticate(user=student)
    response = api.patch(ME_URL, {"email": admin.email}, format="json")
    assert response.status_code == 400
    assert "email" in response.data


def test_me_patch_admin_can_update_name_and_email(api, admin):
    api.force_authenticate(user=admin)
    response = api.patch(
        ME_URL,
        {"first_name": "Nadia", "email": "admin2@certiup.tn"},
        format="json",
    )
    assert response.status_code == 200
    admin.refresh_from_db()
    assert admin.first_name == "Nadia"
    assert admin.email == "admin2@certiup.tn"


def test_me_patch_student_updates_profile_fields(api, student):
    api.force_authenticate(user=student)
    response = api.patch(
        ME_URL,
        {
            "last_name": "Gharbi",
            "filiere": "data_science",
            "objectifs_carriere": "Data engineer.",
        },
        format="json",
    )
    assert response.status_code == 200
    student.refresh_from_db()
    assert student.last_name == "Gharbi"
    assert student.filiere == "data_science"
    assert student.objectifs_carriere == "Data engineer."


def test_me_requires_auth(api):
    response = api.get(ME_URL)
    assert response.status_code == 401


def test_change_password_ok(api, student):
    api.force_authenticate(user=student)
    response = api.post(
        CHANGE_PASSWORD_URL,
        {
            "old_password": "MotDePasse123!",
            "new_password": "NouveauMotDePasse456!",
            "new_password_confirm": "NouveauMotDePasse456!",
        },
        format="json",
    )
    assert response.status_code == 204
    student.refresh_from_db()
    assert student.check_password("NouveauMotDePasse456!")


def test_change_password_wrong_old(api, student):
    api.force_authenticate(user=student)
    response = api.post(
        CHANGE_PASSWORD_URL,
        {
            "old_password": "mauvais",
            "new_password": "NouveauMotDePasse456!",
            "new_password_confirm": "NouveauMotDePasse456!",
        },
        format="json",
    )
    assert response.status_code == 400
    assert "old_password" in response.data
