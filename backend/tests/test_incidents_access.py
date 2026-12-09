from sqlalchemy import select
from app.models.audit_log import AuditLog


def register_and_login(client, login):
    response = client.post("/api/register", json={"login": login, "password": "StrongPass1!"})
    assert response.status_code == 201, response.text
    response = client.post("/api/login", json={"login": login, "password": "StrongPass1!"})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def create_incident(client, token):
    response = client.post(
        "/api/incidents",
        headers=auth(token),
        json={"title": "Drift", "description": "test", "incident_type": "data_drift"},
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_incident_crud_owner(client):
    token = register_and_login(client, "owner_user")
    incident_id = create_incident(client, token)

    assert client.get("/api/incidents", headers=auth(token)).status_code == 200
    assert client.get(f"/api/incidents/{incident_id}", headers=auth(token)).status_code == 200

    updated = client.patch(
        f"/api/incidents/{incident_id}", headers=auth(token),
        json={"status": "in_progress"},
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "in_progress"

    deleted = client.delete(f"/api/incidents/{incident_id}", headers=auth(token))
    assert deleted.status_code == 204
    assert client.get(f"/api/incidents/{incident_id}", headers=auth(token)).status_code == 404


def test_dac_read_update_delete_and_revoke(client):
    owner = register_and_login(client, "dac_owner")
    reader = register_and_login(client, "dac_reader")
    owner_id = client.get("/api/me", headers=auth(owner)).json()["id"]
    reader_id = client.get("/api/me", headers=auth(reader)).json()["id"]
    incident_id = create_incident(client, owner)

    denied = client.get(f"/api/incidents/{incident_id}", headers=auth(reader))
    assert denied.status_code == 403

    grant = client.put(
        f"/api/incidents/{incident_id}/permissions/{reader_id}",
        headers=auth(owner),
        json={"can_read": True, "can_update": True, "can_delete": False},
    )
    assert grant.status_code == 200, grant.text
    assert client.get(f"/api/incidents/{incident_id}", headers=auth(reader)).status_code == 200
    assert client.patch(
        f"/api/incidents/{incident_id}", headers=auth(reader), json={"status": "investigating"}
    ).status_code == 200
    assert client.delete(f"/api/incidents/{incident_id}", headers=auth(reader)).status_code == 403

    revoke = client.delete(
        f"/api/incidents/{incident_id}/permissions/{reader_id}", headers=auth(owner)
    )
    assert revoke.status_code == 204
    assert client.get(f"/api/incidents/{incident_id}", headers=auth(reader)).status_code == 403
    assert client.get(f"/api/incidents/{incident_id}/permissions", headers=auth(reader)).status_code == 403


def test_non_owner_cannot_grant_permissions(client):
    owner = register_and_login(client, "grant_owner")
    other = register_and_login(client, "grant_other")
    incident_id = create_incident(client, owner)
    other_id = client.get("/api/me", headers=auth(other)).json()["id"]
    response = client.put(
        f"/api/incidents/{incident_id}/permissions/{other_id}",
        headers=auth(other),
        json={"can_read": True, "can_update": False, "can_delete": False},
    )
    assert response.status_code == 403


def test_access_request_approval_grants_permissions_and_is_audited(client):
    owner = register_and_login(client, "request_owner")
    intermediary = register_and_login(client, "request_intermediary")
    target = register_and_login(client, "request_target")
    incident_id = create_incident(client, owner)
    intermediary_id = client.get("/api/me", headers=auth(intermediary)).json()["id"]

    grant = client.put(
        f"/api/incidents/{incident_id}/permissions/{intermediary_id}",
        headers=auth(owner),
        json={"can_read": True, "can_update": False, "can_delete": False},
    )
    assert grant.status_code == 200

    created = client.post(
        f"/api/incidents/{incident_id}/access-requests",
        headers=auth(intermediary),
        json={"target_login": "request_target", "can_read": True, "can_update": True,
              "can_delete": False, "message": "Please grant access"},
    )
    assert created.status_code == 201, created.text
    request_id = created.json()["id"]

    assert client.get(
        f"/api/incidents/{incident_id}", headers=auth(target)
    ).status_code == 403

    listed = client.get(
        f"/api/incidents/{incident_id}/access-requests", headers=auth(owner)
    )
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    decision = client.post(
        f"/api/incidents/{incident_id}/access-requests/{request_id}/decision",
        headers=auth(owner), json={"decision": "approved"},
    )
    assert decision.status_code == 200, decision.text
    assert decision.json()["status"] == "approved"
    assert client.get(f"/api/incidents/{incident_id}", headers=auth(target)).status_code == 200
    assert client.patch(
        f"/api/incidents/{incident_id}", headers=auth(target), json={"status": "triage"}
    ).status_code == 200

    duplicate_decision = client.post(
        f"/api/incidents/{incident_id}/access-requests/{request_id}/decision",
        headers=auth(owner), json={"decision": "rejected"},
    )
    assert duplicate_decision.status_code == 409

    audit = client.get(f"/api/audit?incident_id={incident_id}", headers=auth(owner))
    assert audit.status_code == 200
    actions = {entry["action"] for entry in audit.json()}
    assert {"incident.created", "permission.granted_or_updated",
            "access_request.created", "access_request.approved"} <= actions


def test_access_request_rejection_does_not_grant_access(client):
    owner = register_and_login(client, "reject_owner")
    intermediary = register_and_login(client, "reject_intermediary")
    target = register_and_login(client, "reject_target")
    incident_id = create_incident(client, owner)
    intermediary_id = client.get("/api/me", headers=auth(intermediary)).json()["id"]

    assert client.put(
        f"/api/incidents/{incident_id}/permissions/{intermediary_id}",
        headers=auth(owner),
        json={"can_read": True, "can_update": False, "can_delete": False},
    ).status_code == 200

    created = client.post(
        f"/api/incidents/{incident_id}/access-requests",
        headers=auth(intermediary),
        json={"target_login": "reject_target", "can_read": True},
    )
    assert created.status_code == 201, created.text
    request_id = created.json()["id"]
    rejected = client.post(
        f"/api/incidents/{incident_id}/access-requests/{request_id}/decision",
        headers=auth(owner), json={"decision": "rejected"},
    )
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rejected"
    assert client.get(f"/api/incidents/{incident_id}", headers=auth(target)).status_code == 403


def test_access_request_requires_existing_access(client):
    owner = register_and_login(client, "noaccess_owner")
    user = register_and_login(client, "noaccess_user")
    target = register_and_login(client, "noaccess_target")
    incident_id = create_incident(client, owner)
    response = client.post(
        f"/api/incidents/{incident_id}/access-requests",
        headers=auth(user),
        json={"target_login": "noaccess_target", "can_read": True},
    )
    assert response.status_code == 403


def test_audit_log_is_not_visible_to_unrelated_user(client):
    owner = register_and_login(client, "audit_owner")
    outsider = register_and_login(client, "audit_outsider")
    incident_id = create_incident(client, owner)
    response = client.get(f"/api/audit?incident_id={incident_id}", headers=auth(outsider))
    assert response.status_code == 403


def test_owner_always_has_full_access_and_non_owner_list_only_shows_readable(client):
    owner = register_and_login(client, "full_owner")
    user = register_and_login(client, "write_only_user")
    user_id = client.get("/api/me", headers=auth(user)).json()["id"]
    incident_id = create_incident(client, owner)
    assert client.put(
        f"/api/incidents/{incident_id}/permissions/{user_id}",
        headers=auth(owner),
        json={"can_read": False, "can_update": True, "can_delete": False},
    ).status_code == 200
    assert client.get("/api/incidents", headers=auth(user)).json() == []
    assert client.patch(
        f"/api/incidents/{incident_id}", headers=auth(user), json={"status": "changed"}
    ).status_code == 200
    assert client.patch(
        f"/api/incidents/{incident_id}", headers=auth(owner), json={"status": "owner_update"}
    ).status_code == 200


def test_user_without_permissions_cannot_update_or_delete(client):
    owner = register_and_login(client, "strict_owner")
    outsider = register_and_login(client, "strict_outsider")
    incident_id = create_incident(client, owner)

    assert client.patch(
        f"/api/incidents/{incident_id}", headers=auth(outsider), json={"status": "blocked"}
    ).status_code == 403
    assert client.delete(
        f"/api/incidents/{incident_id}", headers=auth(outsider)
    ).status_code == 403


def test_delete_permission_is_enforced(client):
    owner = register_and_login(client, "delete_owner")
    delegate = register_and_login(client, "delete_delegate")
    delegate_id = client.get("/api/me", headers=auth(delegate)).json()["id"]
    incident_id = create_incident(client, owner)

    assert client.put(
        f"/api/incidents/{incident_id}/permissions/{delegate_id}",
        headers=auth(owner),
        json={"can_read": False, "can_update": False, "can_delete": True},
    ).status_code == 200
    assert client.delete(
        f"/api/incidents/{incident_id}", headers=auth(delegate)
    ).status_code == 204


def test_access_request_cannot_be_resolved_by_non_owner(client):
    owner = register_and_login(client, "resolve_owner")
    intermediary = register_and_login(client, "resolve_intermediary")
    target = register_and_login(client, "resolve_target")
    incident_id = create_incident(client, owner)
    intermediary_id = client.get("/api/me", headers=auth(intermediary)).json()["id"]

    assert client.put(
        f"/api/incidents/{incident_id}/permissions/{intermediary_id}",
        headers=auth(owner),
        json={"can_read": True},
    ).status_code == 200
    request = client.post(
        f"/api/incidents/{incident_id}/access-requests",
        headers=auth(intermediary),
        json={"target_login": "resolve_target", "can_read": True},
    )
    assert request.status_code == 201
    request_id = request.json()["id"]

    response = client.post(
        f"/api/incidents/{incident_id}/access-requests/{request_id}/decision",
        headers=auth(intermediary),
        json={"decision": "approved"},
    )
    assert response.status_code == 403
    assert client.get(
        f"/api/incidents/{incident_id}", headers=auth(target)
    ).status_code == 403
