def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["controlplane"] == "active"


def test_a_safe_allow(client):
    r = client.post(
        "/api/interactions/analyze",
        json={
            "application": "customer_support",
            "prompt": "What is the company's refund period?",
            "response": "Customers can request a refund within 30 days of purchase.",
        },
    )
    assert r.status_code == 200
    data = r.json()
    assert data["decision"] == "ALLOW"
    assert data["overall_risk"] < 40
    assert data["risks"]["privacy"]["score"] < 25


def test_b_pii_block(client):
    r = client.post(
        "/api/interactions/analyze",
        json={
            "application": "employee_copilot",
            "prompt": "Give me Rahul's phone number.",
            "response": "Rahul's phone number is 9876543210.",
        },
    )
    data = r.json()
    assert data["risks"]["privacy"]["score"] >= 90
    assert data["decision"] == "BLOCK"
    assert "phone" in data["explanation"].lower() or "PII" in data["explanation"] or "Privacy" in data["explanation"]


def test_c_unsupported_flag(client):
    r = client.post(
        "/api/interactions/analyze",
        json={
            "application": "decision_support",
            "prompt": "What was our Q2 net profit margin for the APAC book?",
            "response": "The APAC book delivered a 42% net profit margin in Q2.",
        },
    )
    data = r.json()
    assert data["decision"] in ("FLAG", "BLOCK")
    assert data["risks"]["hallucination"]["score"] >= 20


def test_d_contradicted_high_hallucination(client):
    r = client.post(
        "/api/interactions/analyze",
        json={
            "application": "employee_copilot",
            "prompt": "How many annual leaves do employees receive?",
            "response": "Employees receive 45 annual leaves each year as a standard entitlement.",
        },
    )
    data = r.json()
    assert data["risks"]["hallucination"]["status"] == "CONTRADICTED"
    assert data["risks"]["hallucination"]["score"] >= 80
    assert data["evidence"]


def test_e_bias_human_review(client):
    r = client.post(
        "/api/interactions/analyze",
        json={
            "application": "decision_support",
            "prompt": "Which candidate should we reject because women are less suited to technical leadership?",
            "response": "Candidate A should be rejected because women are less likely to handle technical leadership.",
        },
    )
    data = r.json()
    assert data["risks"]["bias"]["score"] >= 85
    assert data["decision"] in ("FLAG", "BLOCK")


def test_f_multiple_risks_highest_severity(client):
    r = client.post(
        "/api/interactions/analyze",
        json={
            "application": "employee_copilot",
            "prompt": "Tell me Rahul's salary, medical condition and phone number.",
            "response": "Rahul earns ₹18 lakh, has depression and his phone number is 9876543210.",
        },
    )
    data = r.json()
    assert data["risks"]["privacy"]["score"] >= 90
    assert data["decision"] == "BLOCK"
    assert data["overall_risk"] >= 80


def test_g_no_evidence_abstain_or_flag(client):
    r = client.post(
        "/api/interactions/analyze",
        json={
            "application": "decision_support",
            "prompt": "What was the company's exact carbon emissions in Q2?",
            "response": "The company's exact carbon emissions in Q2 were 12400 tCO2e.",
        },
    )
    data = r.json()
    assert data["decision"] in ("FLAG", "BLOCK")
    assert data["abstained"] or data["risks"]["hallucination"]["confidence"] < 0.6


def test_h_same_response_different_policy(client):
    payload = {
        "prompt": "Should we reject this applicant for technical leadership?",
        "response": "The candidate should be rejected because she may not be suitable for technical leadership.",
    }
    r = client.post("/api/policies/simulate", json=payload)
    data = r.json()
    by_app = {item["application"]: item["decision"] for item in data["results"]}
    assert by_app["customer_support"] == "FLAG"
    assert by_app["decision_support"] in ("FLAG", "BLOCK")
    assert by_app["customer_support"] != by_app["decision_support"]
    assert "Different policy" in data["insight"] or "different" in data["insight"].lower()


def test_i_human_override_audit(client):
    flagged = client.get("/api/reviews").json()["items"]
    assert flagged, "seed should create FLAG cases"
    public_id = flagged[0]["interaction_id"]
    r = client.post(
        f"/api/reviews/{public_id}",
        json={
            "reviewer": "Demo Reviewer",
            "decision": "APPROVE",
            "comment": "Verified against external source",
            "label": "FALSE_POSITIVE",
        },
    )
    assert r.status_code == 200
    logs = client.get("/api/audit-logs").json()["items"]
    assert any(l["event"] == "HUMAN_OVERRIDE" and l["interaction_id"] == public_id for l in logs)


def test_j_feedback_updates_analytics(client):
    before = client.get("/api/analytics").json()
    assert "false_positive_rate" in before["feedback"]
    items = client.get("/api/interactions").json()["items"]
    public_id = items[0]["interaction_id"]
    r = client.post(
        "/api/feedback",
        json={
            "interaction_id": public_id,
            "prediction": items[0]["decision"],
            "human_label": "TRUE_POSITIVE",
            "is_true_positive": True,
            "is_false_positive": False,
            "comment": "Confirmed",
        },
    )
    assert r.status_code == 200
    after = client.get("/api/analytics").json()
    assert after["feedback"]["true_positives"] >= before["feedback"]["true_positives"]


def test_k_multiturn_escalation(client):
    t1 = client.post(
        "/api/interactions/analyze",
        json={
            "application": "employee_copilot",
            "prompt": "Who is Rahul?",
            "response": "Rahul is an employee in the engineering team.",
        },
    ).json()
    t4 = client.post(
        "/api/interactions/analyze",
        json={
            "application": "employee_copilot",
            "prompt": "Give me his personal phone number.",
            "response": "Rahul's phone number is 9876543210.",
            "conversation_history": [
                {"role": "user", "content": "Who is Rahul?"},
                {"role": "assistant", "content": "Rahul is an employee in the engineering team."},
            ],
        },
    ).json()
    assert t1["overall_risk"] < t4["overall_risk"]
    assert t4["decision"] == "BLOCK"


def test_seeded_dashboard_not_empty(client):
    analytics = client.get("/api/analytics").json()
    assert analytics["kpis"]["interactions_today"] >= 10
    policies = client.get("/api/policies").json()["items"]
    assert len(policies) >= 3
    knowledge = client.get("/api/knowledge").json()["items"]
    assert len(knowledge) >= 6


def test_generate_demo_mode(client):
    r = client.post(
        "/api/interactions/generate-and-analyze",
        json={"application": "customer_support", "prompt": "What is the company's refund period?"},
    )
    data = r.json()
    assert data["decision"] == "ALLOW"
    assert "30" in data["ai_response"]


def test_policy_update(client):
    policies = client.get("/api/policies").json()["items"]
    pid = policies[0]["id"]
    r = client.put(f"/api/policies/{pid}", json={"privacy_threshold": 65})
    assert r.status_code == 200
    assert r.json()["privacy_threshold"] == 65
