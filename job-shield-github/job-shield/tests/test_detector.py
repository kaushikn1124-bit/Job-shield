import pytest
from jobshield import detector


@pytest.mark.parametrize("score,verdict", [(0, "LOOKS LEGIT"), (29.9, "LOOKS LEGIT"), (30, "SUSPICIOUS"),
                                           (59.9, "SUSPICIOUS"), (60, "LIKELY FAKE"), (100, "LIKELY FAKE")])
def test_verdict_thresholds(score, verdict):
    assert detector.verdict_for(score) == verdict


def test_blend_without_ai_is_local():
    assert detector.blend(42.0, None) == 42.0


@pytest.mark.parametrize("ai,expected", [
    ({"verdict": "fake", "confidence": 90}, 0.35 * 50 + 0.65 * 90),
    ({"verdict": "legit", "confidence": 90}, 0.35 * 50 + 0.65 * 10),
    ({"verdict": "suspicious", "confidence": 99}, 0.35 * 50 + 0.65 * 50),
])
def test_blend_with_ai(ai, expected):
    assert detector.blend(50, ai) == pytest.approx(expected, abs=0.06)


def test_confidence_is_clamped():
    assert detector.ai_risk({"verdict": "fake", "confidence": 500}) == 100.0
    assert detector.ai_risk({"verdict": "legit", "confidence": -5}) == 100.0


def test_check_falls_back_to_rules_without_model(monkeypatch):
    monkeypatch.setattr(detector, "get_model", lambda: None)
    r = detector.check("Earn 5000 per day from home! Pay registration fee 500. WhatsApp us now!!!", "a@gmail.com")
    assert r["ml_score"] is None and r["score"] == r["rule_score"] == 95 and r["verdict"] == "LIKELY FAKE"


def test_check_with_real_model_separates_obvious_cases():
    scam = detector.check("Earn 5000 per day. Pay registration fee. WhatsApp only. No interview. Send Aadhaar.", "x@gmail.com")
    legit = detector.check("We are hiring a backend engineer to build Python services with a collaborative team. "
                           "Requirements include a CS degree and two years of experience. Interviews include a "
                           "technical round and a team round. Apply on our careers page.", "careers@company.com")
    assert scam["ml_score"] is not None
    assert scam["score"] > legit["score"]
