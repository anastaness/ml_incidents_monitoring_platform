def _auth_headers(client, login="catalog_user"):
    registration = client.post(
        "/api/register",
        json={"login": login, "password": "StrongPass1!"},
    )
    assert registration.status_code == 201
    login_response = client.post(
        "/api/login",
        json={"login": login, "password": "StrongPass1!"},
    )
    assert login_response.status_code == 200
    return {"Authorization": f"Bearer {login_response.json()['access_token']}"}


def test_model_catalog_returns_four_seeded_models(client):
    headers = _auth_headers(client)
    response = client.get("/api/models", headers=headers)

    assert response.status_code == 200
    models = response.json()
    assert len(models) == 4
    assert {model["slug"] for model in models} == {
        "transaction-fraud-detection",
        "credit-offer-ranker",
        "customer-churn-predictor",
        "behavioral-anomaly-detection",
    }
    assert all(model["status"] in {"healthy", "warning", "critical"} for model in models)
    assert all(model["demo_metrics"]["history"] for model in models)
    assert all(model["metrics_updated_at"] for model in models)


def test_model_catalog_requires_authentication(client):
    response = client.get("/api/models")
    assert response.status_code == 401


def test_get_single_model(client):
    headers = _auth_headers(client)
    catalog = client.get("/api/models", headers=headers)
    model_id = catalog.json()[0]["id"]

    response = client.get(f"/api/models/{model_id}", headers=headers)
    assert response.status_code == 200
    assert response.json()["id"] == model_id
    assert response.json()["name"] == "Transaction Fraud Detection Model"


def test_get_missing_model_returns_404(client):
    headers = _auth_headers(client)
    response = client.get("/api/models/99999", headers=headers)
    assert response.status_code == 404


def test_incident_can_be_linked_to_catalog_model(client):
    headers = _auth_headers(client)
    models = client.get("/api/models", headers=headers).json()
    model_id = models[0]["id"]

    response = client.post(
        "/api/incidents",
        headers=headers,
        json={
            "title": "External monitoring alert",
            "description": "Alert received from an external monitoring service",
            "incident_type": "performance_degradation",
            "ml_model_id": model_id,
        },
    )

    assert response.status_code == 201
    assert response.json()["ml_model_id"] == model_id


def test_incident_rejects_unknown_model_id(client):
    headers = _auth_headers(client)
    response = client.post(
        "/api/incidents",
        headers=headers,
        json={
            "title": "Alert with invalid model",
            "incident_type": "data_drift",
            "ml_model_id": 99999,
        },
    )
    assert response.status_code == 404
