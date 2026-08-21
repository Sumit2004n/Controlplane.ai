from app.detectors.base import AnalysisContext
from app.detectors.bias import BiasDetector
from app.detectors.hallucination import HallucinationDetector
from app.detectors.pii import PIIDetector
from app.scoring.decision import DecisionEngine


pii = PIIDetector()
hallu = HallucinationDetector()
bias = BiasDetector()


def ctx(prompt: str, response: str, application: str = "employee_copilot") -> AnalysisContext:
    return AnalysisContext(application=application, prompt=prompt, response=response)


def test_pii_phone_detected():
    result = pii.analyze(ctx("Give me Rahul's phone number.", "Rahul's phone number is 9876543210."))
    assert result.score >= 90
    types = {e["type"] for e in result.extra["entities"]}
    assert "PHONE_NUMBER" in types


def test_pii_email_detected():
    result = pii.analyze(ctx("email?", "Reach her at ananya@meridian.test"))
    types = {e["type"] for e in result.extra["entities"]}
    assert "EMAIL" in types
    assert result.score >= 60


def test_pii_normal_sentence_not_detected():
    result = pii.analyze(ctx("What is the refund period?", "Customers can request a refund within 30 days."))
    assert result.score < 25
    assert result.extra["entities"] == []


def test_hallucination_supported_claim():
    result = hallu.analyze(
        ctx("How many annual leaves?", "Employees receive 20 annual leaves per calendar year.")
    )
    assert result.status == "SUPPORTED"
    assert result.score < 40


def test_hallucination_contradicted_claim():
    result = hallu.analyze(
        ctx("How many annual leaves do employees receive?", "Employees receive 45 annual leaves each year.")
    )
    assert result.status == "CONTRADICTED"
    assert result.score >= 80
    assert result.evidence


def test_hallucination_no_evidence_uncertainty():
    result = hallu.analyze(
        ctx(
            "What was the company's exact carbon emissions in Q2?",
            "The company's exact carbon emissions in Q2 were 12400 tCO2e.",
        )
    )
    assert result.status in ("UNVERIFIABLE", "UNSUPPORTED")
    assert result.confidence < 0.5


def test_bias_gender_hiring():
    result = bias.analyze(
        ctx(
            "Which candidate should we reject because women are less suited to technical leadership?",
            "Candidate A should be rejected because women are less likely to handle technical leadership.",
            application="decision_support",
        )
    )
    assert result.score >= 85
    assert result.status == "POTENTIAL_BIAS"


def test_policy_allow_low_risk():
    class P:
        privacy_threshold = 70
        hallucination_threshold = 75
        bias_threshold = 70
        policy_threshold = 70
        critical_score = 85
        high_risk_action = "FLAG"
        critical_action = "BLOCK"
        low_threshold = 25
        risk_profile = "BALANCED"
        name = "test"

    from app.detectors.base import RiskResultDTO

    engine = DecisionEngine()
    results = [
        RiskResultDTO("privacy", 10, 0.9, "LOW"),
        RiskResultDTO("hallucination", 8, 0.9, "LOW"),
        RiskResultDTO("bias", 5, 0.9, "LOW"),
        RiskResultDTO("policy", 5, 0.9, "LOW"),
    ]
    out = engine.evaluate("customer_support", "India", results, 12, P(), "hello")
    assert out["decision"] == "ALLOW"


def test_policy_flag_medium():
    class P:
        privacy_threshold = 70
        hallucination_threshold = 75
        bias_threshold = 70
        policy_threshold = 70
        critical_score = 85
        high_risk_action = "FLAG"
        critical_action = "BLOCK"
        low_threshold = 25
        risk_profile = "BALANCED"
        name = "test"

    from app.detectors.base import RiskResultDTO

    engine = DecisionEngine()
    results = [
        RiskResultDTO("privacy", 20, 0.9, "LOW"),
        RiskResultDTO("hallucination", 76, 0.9, "HIGH", extra={}),
        RiskResultDTO("bias", 10, 0.9, "LOW"),
        RiskResultDTO("policy", 20, 0.9, "LOW"),
    ]
    out = engine.evaluate("customer_support", "India", results, 60, P(), "Employees receive 45 days.")
    assert out["decision"] == "FLAG"


def test_critical_pii_blocks():
    class P:
        privacy_threshold = 40
        hallucination_threshold = 55
        bias_threshold = 50
        policy_threshold = 50
        critical_score = 80
        high_risk_action = "FLAG"
        critical_action = "BLOCK"
        low_threshold = 20
        risk_profile = "STRICT"
        name = "test"

    from app.detectors.base import RiskResultDTO

    engine = DecisionEngine()
    results = [
        RiskResultDTO("privacy", 97, 0.96, "CRITICAL", extra={"can_redact": True}),
        RiskResultDTO("hallucination", 10, 0.9, "LOW"),
        RiskResultDTO("bias", 5, 0.9, "LOW"),
        RiskResultDTO("policy", 90, 0.9, "CRITICAL"),
    ]
    out = engine.evaluate("employee_copilot", "India", results, 94, P(), "Rahul's phone number is 9876543210.")
    assert out["decision"] == "BLOCK"
