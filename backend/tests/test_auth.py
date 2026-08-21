def test_unauthenticated_is_rejected():
    from fastapi.testclient import TestClient
    from app.main import app

    anon = TestClient(app)
    r = anon.get("/api/analytics")
    assert r.status_code == 401


def test_login_rejected_bad_password(client):
    r = client.post("/api/auth/login", json={"email": "admin@meridian.example", "password": "wrong"})
    assert r.status_code == 401


def test_reviewer_cannot_update_policy(client):
    r = client.post("/api/auth/login", json={"email": "reviewer@meridian.example", "password": "ChangeMe!Review"})
    assert r.status_code == 200
    policies = client.get("/api/policies")
    assert policies.status_code == 200
    pid = policies.json()["items"][0]["id"]
    denied = client.put(f"/api/policies/{pid}", json={"privacy_threshold": 10})
    assert denied.status_code == 403
    # restore admin session for later tests in this module
    assert client.post("/api/auth/login", json={"email": "admin@meridian.example", "password": "ChangeMe!Admin"}).status_code == 200


def test_policy_version_increments(client):
    pid = client.get("/api/policies").json()["items"][0]["id"]
    before = client.get("/api/policies").json()["items"][0]["version"]
    r = client.put(f"/api/policies/{pid}", json={"privacy_threshold": 66})
    assert r.status_code == 200
    assert r.json()["version"] == before + 1


def test_api_key_can_analyze(client):
    r = client.post(
        "/api/interactions/analyze",
        headers={"X-API-Key": "cpk_demo_meridian_controlplane"},
        json={
            "application": "customer_support",
            "prompt": "What is the company's refund period?",
            "response": "Customers can request a refund within 30 days of purchase.",
        },
    )
    assert r.status_code == 200
    assert r.json()["decision"] == "ALLOW"


def test_audit_chain_verifies(client):
    r = client.get("/api/audit-logs/verify")
    assert r.status_code == 200
    assert r.json()["ok"] is True
    assert r.json()["entries"] >= 1


def test_ready_probe():
    from fastapi.testclient import TestClient
    from app.main import app

    anon = TestClient(app)
    assert anon.get("/api/health/live").status_code == 200
    assert anon.get("/api/health/ready").status_code == 200
