def test_register_success(client):
    response = client.post(
        "/api/register",
        json={
            "login": "new_user",
            "password": "StrongPass1!",
        },
    )

    assert response.status_code == 201
    assert response.json()["login"] == "new_user"
    assert "password" not in response.json()
    assert "password_hash" not in response.json()


def test_register_duplicate_login(client):
    user_data = {
        "login": "existing_user",
        "password": "StrongPass1!",
    }

    first_response = client.post(
        "/api/register",
        json=user_data,
    )

    second_response = client.post(
        "/api/register",
        json=user_data,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409
    assert second_response.json()["detail"] == (
        "This login is already registered"
    )


def test_register_weak_password(client):
    response = client.post(
        "/api/register",
        json={
            "login": "weak_user",
            "password": "weakpass",
        },
    )

    assert response.status_code == 422
def test_register_login_too_short(client):
    response = client.post(
        "/api/register",
        json={"login": "ab", "password": "StrongPass1!"},
    )
    assert response.status_code == 422


def test_register_login_too_long(client):
    response = client.post(
        "/api/register",
        json={"login": "a" * 33, "password": "StrongPass1!"},
    )
    assert response.status_code == 422


def test_register_login_cyrillic(client):
    response = client.post(
        "/api/register",
        json={"login": "тестовый", "password": "StrongPass1!"},
    )
    assert response.status_code == 422


def test_register_login_with_space(client):
    response = client.post(
        "/api/register",
        json={"login": "test user", "password": "StrongPass1!"},
    )
    assert response.status_code == 422


def test_register_empty_login(client):
    response = client.post(
        "/api/register",
        json={"login": "", "password": "StrongPass1!"},
    )
    assert response.status_code == 422


def test_register_empty_password(client):
    response = client.post(
        "/api/register",
        json={"login": "empty_pass", "password": ""},
    )
    assert response.status_code == 422


def test_register_password_without_uppercase(client):
    response = client.post(
        "/api/register",
        json={"login": "no_upper", "password": "strongpass1!"},
    )
    assert response.status_code == 422


def test_register_password_without_lowercase(client):
    response = client.post(
        "/api/register",
        json={"login": "no_lower", "password": "STRONGPASS1!"},
    )
    assert response.status_code == 422


def test_register_password_without_digit(client):
    response = client.post(
        "/api/register",
        json={"login": "no_digit", "password": "StrongPass!"},
    )
    assert response.status_code == 422


def test_register_password_without_special_character(client):
    response = client.post(
        "/api/register",
        json={"login": "no_special", "password": "StrongPass1"},
    )
    assert response.status_code == 422


def test_register_password_too_short(client):
    response = client.post(
        "/api/register",
        json={"login": "short_pass", "password": "Aa1!"},
    )
    assert response.status_code == 422


def test_register_login_allowed_symbols(client):
    response = client.post(
        "/api/register",
        json={"login": "Ab.c_12-x", "password": "StrongPass1!"},
    )
    assert response.status_code == 201


def test_me_with_valid_token(client):
    client.post("/api/register", json={"login": "me_user", "password": "StrongPass1!"})
    login = client.post("/api/login", json={"login": "me_user", "password": "StrongPass1!"})
    response = client.get("/api/me", headers={"Authorization": f"Bearer {login.json()['access_token']}"})
    assert response.status_code == 200
    assert response.json()["login"] == "me_user"


def test_me_without_token(client):
    response = client.get("/api/me")
    assert response.status_code in (401, 403)


def test_me_with_invalid_token(client):
    response = client.get("/api/me", headers={"Authorization": "Bearer invalid.token.value"})
    assert response.status_code == 401
